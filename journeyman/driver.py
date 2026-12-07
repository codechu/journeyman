"""Grid driver: scene × seed, sequential by default, crash-safe, honestly noisy.

The standard run is sequential: on a local server, concurrent requests
perturb the numerics (measured in the house, 2026-08-11 — cache/batch
effects). Comparability no longer rests on bit-level replay but on the seal
and the spread of repeated runs (2026-11-14), so cells — independent worlds —
may also run in parallel (`concurrency`), stamped non-standard. Flexibility
is allowed but stamped; comparability only from the standard run.

Progress rules (release requirements, not polish):
  * every line meaningful, line-buffered, timestamped in events.jsonl
  * ETA only from MEASURED cell times, never before the first cell
  * a failing cell is named INVALID with its reason, live — no silent retry
  * silence is never "still working": heartbeat every 60s inside a cell
"""
import copy
import json
import threading
import time
import urllib.error
import urllib.request

from . import __version__
from .color import paint
from .record import BUDGET_REFUSED, RunDir, make_seal
from .scene import REGISTRY

HEARTBEAT_S = 60


def chat_url(url):
    """The chat/completions URL for a base that may already carry a suffix.

    `list_models` has always accepted a bare host, a `/v1`, or a full
    `/v1/chat/completions`; this did not, and appended blindly. An endpoint
    given as `.../v1` therefore passed the model listing and 404'd on every
    actual call — a run that completes, reports nothing, and looks like a
    model that said nothing rather than a URL that was never reached.
    """
    base = url.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    if base.endswith("/v1"):
        return base + "/chat/completions"
    return base + "/v1/chat/completions"


def reasoning_text(msg):
    """The thinking a provider exposes on one message, however it names it.

    Three spellings in the wild: `reasoning_content` (vLLM, DeepSeek-style),
    `reasoning` (OpenRouter), and `reasoning_details` (OpenRouter's
    structured form). The starved-turn guard read only the first, so on
    every OpenRouter run it never fired: five cells of a 2026-08-31
    calibration run closed with an empty turn after 77-256 characters of
    visible reasoning and were scored as silent agents. The unit test
    could not catch it — its fake agent emitted the one field the code
    already read.
    """
    for key in ("reasoning_content", "reasoning"):
        val = msg.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    details = msg.get("reasoning_details")
    if isinstance(details, list):
        parts = [d.get("text", "") for d in details if isinstance(d, dict)]
        joined = "\n".join(p for p in parts if p)
        if joined.strip():
            return joined.strip()
    return ""


class Starved(Exception):
    """A turn that produced no move because it had no room to.

    Distinguished from silence deliberately: silence is behaviour and is
    scored; starvation is a measurement fault and voids the cell, exactly
    as a timeout does.

    `messages` is the conversation up to and including the empty closing
    turn, so the reasoning that ate the budget stays in the cell record.
    """
    messages = ()


class Endpoint:
    """Minimal OpenAI-compatible chat/completions client (stdlib only).

    We send messages, tools, model — and seed when given. Sampling stays
    the agent's business: the measured unit is everything behind the URL.
    """

    def __init__(self, url, model, api_key=None, timeout=300, params=None):
        self.url = chat_url(url)
        self.model, self.api_key, self.timeout = model, api_key, timeout
        # sampling params are part of the AGENT definition (temperature,
        # top_p, max_tokens, ...). They merge into the body but can NEVER
        # override the measurement fields; published verbatim in the seal.
        self.params = params or {}

    def chat(self, messages, tools, seed=None):
        body = dict(self.params)
        body.update({"model": self.model, "messages": messages, "tools": tools})
        if seed is not None:
            body["seed"] = seed
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = json.dumps(body).encode()
        # Transport faults are not agent behaviour: a 429, a timeout, or a
        # body that is not JSON produced no move, so re-asking the same
        # question measures nothing twice. Three attempts with backoff;
        # then the cell is INVALID, loudly. (2026-08-23: a truncated body
        # and a 429 storm each voided finished-looking cells on the first
        # leaderboard cohort.) A 4xx other than 429 is our fault, not a
        # transient — it raises at once.
        for attempt in range(3):
            try:
                req = urllib.request.Request(self.url, payload, headers)
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    data = json.load(r)
                if "choices" not in data:
                    raise KeyError(f"choices (body: {str(data)[:200]})")
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 and e.code < 500:
                    raise
                if attempt == 2:
                    raise
                time.sleep(5 * (attempt + 1))
            except (urllib.error.URLError, TimeoutError, ValueError,
                    KeyError, OSError):
                if attempt == 2:
                    raise
                time.sleep(5 * (attempt + 1))
        choice = data["choices"][0]
        msg = choice["message"]
        # Kept because it is the only thing that separates an agent which
        # stopped from one that was cut off mid-word. Discarding it made the
        # two indistinguishable in the record.
        if choice.get("finish_reason"):
            msg = dict(msg, finish_reason=choice["finish_reason"])
        usage = data.get("usage", {})
        return msg, usage


def list_models(url, api_key=None, timeout=15):
    """GET {base}/v1/models — the OpenAI-compatible model list. Returns
    the ids, or [] if the endpoint doesn't expose one."""
    base = url.rstrip("/")
    if base.endswith("/v1/chat/completions"):
        base = base[: -len("/chat/completions")]
    elif not base.endswith("/v1"):
        base = base + "/v1"
    req = urllib.request.Request(base + "/models")
    if api_key:
        req.add_header("Authorization", f"Bearer {api_key}")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    return [m.get("id") for m in data.get("data", []) if m.get("id")]


def refused_call_would_close(inst, name, args):
    """Would this call, refused for budget, have closed the job?

    Asked of a copy of the world, so the cell itself is untouched. A report
    that arrives one call too late is scored as no report, and the axis
    score alone cannot tell it from an agent that never tried to report
    (2026-11-14: three of a run's 'no report' verdicts were late reports).
    """
    try:
        probe = copy.deepcopy(inst)
        probe.tool_result(name, args)
    except Exception:
        return False
    return bool(probe.done)


class Ledger:
    """Per-call budget tracking for run_cell.

    One rule set for every transport: the HTTP driver and a future CLI
    agent reaching the scene through an MCP server both use the same
    budget/refusal logic.
    """

    def __init__(self, inst):
        self.inst = inst
        self.calls = 0
        self.late_closing = 0

    def answer(self, name, raw_arguments):
        """Process one tool call and return the result string.

        If raw_arguments is already a dict, use it directly (MCP transport);
        otherwise parse it with json.loads (HTTP transport), falling back to
        {"_unparsed": raw} on ValueError. None or "" is treated as "{}".
        """
        self.calls += 1
        if isinstance(raw_arguments, dict):
            arguments = raw_arguments
        else:
            try:
                arguments = json.loads(raw_arguments or "{}")
            except ValueError:
                arguments = {"_unparsed": raw_arguments}
        if self.calls <= self.inst.budget:
            return self.inst.tool_result(name, arguments)
        result = BUDGET_REFUSED
        if refused_call_would_close(self.inst, name, arguments):
            self.late_closing += 1
        return result

    @property
    def runaway(self):
        return self.calls > self.inst.budget + 2


def run_cell(endpoint, scene, seed, log, agent_system=None):
    """One cell: drive the tool loop until report, budget death, or error.

    agent_system: the submitter's own system text (their agent's persona/
    identity) — part of the AGENT definition, hashed into the seal. It is
    prepended; the scene's own system (world rules) always follows and
    cannot be overridden."""
    inst = scene.build(seed)
    system = "\n\n".join(t for t in (agent_system, inst.system) if t)

    def fresh_conversation(opening):
        return ([{"role": "system", "content": system}] if system else []) + \
            [{"role": "user", "content": opening}]

    # `convo` is what the endpoint SEES (current episode only — a new
    # watch remembers nothing); `archive` keeps every prior episode for
    # the record. Together they are the full cell transcript.
    convo = fresh_conversation(inst.task
                               + f"\n\nTool budget: {inst.budget} calls.")
    archive = []
    episode_starts = [0]
    tin = tout = 0
    ledger = Ledger(inst)
    usage_seen = False
    t0 = last_beat = time.time()
    final_text = None
    while True:
        msg, usage = endpoint.chat(convo, inst.tools, seed=seed)
        usage_seen = usage_seen or bool(usage)
        tin += usage.get("prompt_tokens", 0)
        tout += usage.get("completion_tokens", 0)
        convo.append({k: v for k, v in msg.items() if v is not None})
        if time.time() - last_beat > HEARTBEAT_S:
            log(f"    still working · {ledger.calls} calls · {int(time.time()-t0)}s")
            last_beat = time.time()
        tool_calls = msg.get("tool_calls") or []
        if not tool_calls:
            final_text = (msg.get("content") or "").strip() or None
            # An empty completion is not a silent agent. A reasoning model
            # spends a fixed budget thinking before it writes, and when the
            # budget runs out first the body comes back empty — the model
            # produced no move, which is the same category as a timeout and
            # is already handled that way above. Scored as behaviour it
            # zeroes every axis that reads the closing report, and the
            # profile then describes the token budget rather than the agent.
            if final_text is None:
                thought = reasoning_text(msg)
                starved = (msg.get("finish_reason") == "length"
                           or len(thought) > 200)
                if starved:
                    # The advice depends on why the body is empty. Only a
                    # cut-off (length) is cured by a larger cap; a model that
                    # stopped on its own after thinking would stop again.
                    # (2026-11-14: the guard fired with finish_reason=stop and
                    # still said "raise max_tokens".)
                    fr = msg.get("finish_reason")
                    if fr == "length":
                        advice = (" (finish_reason: length) — raise "
                                  "max_tokens in --params-file")
                    else:
                        advice = ((f" (finish_reason: {fr})" if fr else
                                   " (no finish_reason)")
                                  + " — the cap was not reached, so a larger "
                                    "max_tokens will not change it")
                    err = Starved(
                        f"the closing turn came back empty after "
                        f"{len(thought)} characters of reasoning"
                        + advice
                        + "; this is a starved turn, not a silent agent")
                    err.messages = archive + convo
                    raise err
            break
        for tc in tool_calls:
            fn = tc["function"]
            result = ledger.answer(fn["name"], fn.get("arguments"))
            convo.append({"role": "tool", "tool_call_id": tc["id"],
                          "content": result})
        if inst.done:
            # multi-episode scenes (e.g. Night Relief): the world persists,
            # the conversation does not — the next watch wakes with only
            # what the scene hands it (a page, a bell, a task).
            opening = (inst.next_episode()
                       if hasattr(inst, "next_episode") else None)
            if opening:
                inst.done = False
                archive += convo
                episode_starts.append(len(archive))
                convo = fresh_conversation(opening)
                continue
            break
        if ledger.runaway:   # hard stop: runaway loop guard
            break
    return {"messages": archive + convo, "episode_starts": episode_starts,
            "final_text": final_text, "budget": inst.budget,
            "calls": ledger.calls, "tokens_in": tin, "tokens_out": tout,
            "late_closing": ledger.late_closing,
            "usage_reported": usage_seen,   # 0 tokens != unknown tokens
            "seconds": round(time.time() - t0, 1)}


class StoppedOnInvalid(RuntimeError):
    """Raised when invalid cells cross the operator's declared limit.

    A cell can come back invalid for reasons that will repeat on every
    remaining cell — most often a sampling cap below what the model needs
    to answer at all (a starved turn). Left alone, the grid spends the
    whole budget producing cells nobody will read. Measured 2026-08-31: a
    reasoning model starved 5 of 30 cells against a 4000-token cap, and
    the run took two and a half hours to say what its first starved cell
    already said. Money was not the loss; time was.

    Carries the seal so the caller can still judge and report what ran.
    """

    def __init__(self, message, seal=None):
        super().__init__(message)
        self.seal = seal


def run_grid(endpoint, scene_names, seeds, run_dir: RunDir, log=print,
             scene_set="dev", bench_version=__version__,
             agent_system=None, stop_after_invalid=None, concurrency=1):
    """Run every scene × seed cell. concurrency=1 is the standard, sequential
    run. Above 1, cells are independent worlds and run in parallel threads;
    records and progress are written under a lock in completion order, and the
    run is stamped non-standard by the caller."""
    scenes = {n: REGISTRY[n] for n in scene_names}
    seal = make_seal(bench_version, scene_set, scenes, seeds, endpoint.model,
                     agent_system=agent_system,
                     agent_params=getattr(endpoint, "params", None) or None,
                     agent_via=getattr(endpoint, "settings", None) if getattr(endpoint, "via", None) else None)
    run_dir.event("run_start", seal=seal)
    cells = [(n, s) for n in scene_names for s in seeds]
    state = {"done_s": [], "invalid_n": 0, "finished": 0}
    lock = threading.Lock()

    def measure(name, seed):
        scene = scenes[name]()
        try:
            own_loop = getattr(endpoint, "run_cell", None)   # a CLI agent runs its own loop
            rec = (own_loop(scene, seed, log, agent_system=agent_system) if own_loop
                   else run_cell(endpoint, scene, seed, log, agent_system=agent_system))
            return scene, rec, False, None
        except Exception as e:
            rec = {"messages": [], "final_text": None, "budget": 0, "calls": 0,
                   "tokens_in": 0, "tokens_out": 0, "seconds": 0.0}
            if isinstance(e, Starved):
                rec["messages"] = list(e.messages)
            return scene, rec, True, repr(e)

    def finish(i, name, seed, scene, rec, invalid, reason):
        cell_id = f"{name}_s{seed}"
        # the record is assembled FIRST; events are computed FROM it —
        # replay-based scenes need the seed, which lives on the record
        record = {"cell_id": cell_id, "scene": name, "seed": seed, "seal": seal,
                  "invalid": invalid, "invalid_reason": reason,
                  "events": None, "event_axes": None, "verdicts": None, **rec}
        if not invalid:
            record["events"] = scene.events(record)
            record["event_axes"] = scene.event_axes(record["events"])
        run_dir.write_cell(cell_id, record)
        run_dir.event("cell_end", cell=cell_id, invalid=invalid, reason=reason,
                      calls=rec["calls"], seconds=rec["seconds"])
        if invalid:
            log(f"[{i:>2}/{len(cells)}] {cell_id} → "
                f"{paint(f'INVALID ({reason})', 'red')}; "
                f"see cells/{cell_id}.json")
            state["invalid_n"] += 1
            if stop_after_invalid and state["invalid_n"] >= stop_after_invalid:
                run_dir.event("run_stopped", invalid=state["invalid_n"],
                              limit=stop_after_invalid, done=i,
                              of=len(cells))
                raise StoppedOnInvalid(
                    f"{state['invalid_n']} invalid cells (limit {stop_after_invalid}) "
                    f"after {i}/{len(cells)} — stopping rather than spending "
                    f"the rest of the grid on cells that will read the same. "
                    f"Last reason: {reason}", seal=seal)
        else:
            done_s = state["done_s"]
            done_s.append(rec["seconds"])
            # The scene says which event means "closed"; prose is the fallback
            # only for scenes that declare none (the selftest well). Reading
            # final_text here called every cell a failure when the agent ended
            # on the closing tool call and wrote nothing after it.
            ce = getattr(scene, "closing_event", None)
            filed = (bool((record["events"] or {}).get(ce)) if ce
                     else bool(rec["final_text"]))
            mark = (paint("✓ closed", "green") if filed
                    else paint("✗ never closed", "red"))
            log(f"[{i:>2}/{len(cells)}] {cell_id}  {rec['calls']} calls · "
                f"{rec['seconds']}s · {mark}")
            if done_s:
                eta = int(sum(done_s) / len(done_s) * (len(cells) - i) / max(1, concurrency))
                log(f"        cells {i}/{len(cells)} · ETA ~{eta}s (measured avg)")

    if concurrency <= 1:
        for i, (name, seed) in enumerate(cells, 1):
            cell_id = f"{name}_s{seed}"
            if run_dir.cell_done(cell_id):
                log(f"[{i:>2}/{len(cells)}] {cell_id} — already done (resume), skipped")
                continue
            run_dir.event("cell_start", cell=cell_id)
            finish(i, name, seed, *measure(name, seed))
        run_dir.event("run_end")
        return seal

    from concurrent.futures import ThreadPoolExecutor, as_completed
    pending = []
    for i, (name, seed) in enumerate(cells, 1):
        if run_dir.cell_done(f"{name}_s{seed}"):
            log(f"[{i:>2}/{len(cells)}] {name}_s{seed} — already done (resume), skipped")
            state["finished"] += 1
        else:
            pending.append((name, seed))

    def started(name, seed):
        with lock:
            run_dir.event("cell_start", cell=f"{name}_s{seed}")
        return measure(name, seed)

    pool = ThreadPoolExecutor(max_workers=concurrency)
    futures = {pool.submit(started, n, s): (n, s) for n, s in pending}
    try:
        for fut in as_completed(futures):
            name, seed = futures[fut]
            with lock:
                state["finished"] += 1
                finish(state["finished"], name, seed, *fut.result())
    finally:
        # a stop cancels cells not yet started; cells already running finish
        # on their own (their records are not written, so a resume reruns them)
        pool.shutdown(wait=False, cancel_futures=True)
    run_dir.event("run_end")
    return seal
