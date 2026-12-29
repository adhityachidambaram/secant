(() => {
  const showTarget = () => {
    document.querySelectorAll(".evidence.shown").forEach((e) => e.classList.remove("shown"));
    const target = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!target || !target.classList.contains("evidence")) return;
    for (let fold = target; fold; fold = fold.parentElement.closest("details")) fold.open = true;
    target.classList.add("shown");
    target.scrollIntoView({ block: "start" });
    target.querySelector("summary").focus({ preventScroll: true });
  };
  addEventListener("hashchange", showTarget);
  document.addEventListener("click", (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (link && link.hash === location.hash) showTarget();
  });
  showTarget();

  const form = document.getElementById("decide");
  const message = document.getElementById("message");
  const command = document.getElementById("command");
  const token = form.dataset.token;
  const say = (text, kind) => { message.textContent = text; message.className = kind || ""; };
  const quote = (text) => "'" + text.replace(/\s+/g, " ").replace(/[\u2018\u2019\u201a\u201b]/g, "'").replace(/["\u201c\u201d\u201e]/g, "").replace(/'/g, "''") + "'";

  const packagePath = () => {
    if (location.protocol !== "file:") return "approval_package.json";
    return decodeURIComponent(location.pathname).replace(/^\/([A-Za-z]:)/, "$1").replace(/[^/]*$/, "approval_package.json");
  };

  const record = async (body) => {
    const buttons = form.querySelectorAll("button");
    buttons.forEach((b) => { b.disabled = true; });
    try {
      const reply = await fetch("/decision", { method: "POST", headers: { "Content-Type": "application/json", "X-Secant-Token": token }, body: JSON.stringify(body) });
      const result = await reply.json();
      if (!reply.ok) return say(`Not recorded: ${result.error}.`, "bad");
      say(`Recorded: ${{ approve: "approved", reject: "rejected", send_back: "sent back" }[result.decision]} by ${result.reviewer}. Secant has applied nothing.`, "good");
    } catch {
      say("Not recorded: the review server is not answering. Start it again and reload this page.", "bad");
    } finally {
      buttons.forEach((b) => { b.disabled = false; });
    }
  };

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const body = { decision: event.submitter.value, reviewer: form.reviewer.value.trim(), reason: form.reason.value.trim(), plan_hash: form.dataset.hash };
    const empty = !body.reviewer ? form.reviewer : !body.reason ? form.reason : null;
    if (empty) {
      say(empty === form.reviewer ? "Enter your name first." : "Enter a reason first.", "bad");
      return empty.focus();
    }
    if (token) return record(body);
    command.querySelector("pre").textContent = `python -m agent.decide --package ${quote(packagePath())} --decision ${body.decision} --reviewer ${quote(body.reviewer)} --reason ${quote(body.reason)} --plan-hash ${body.plan_hash}`;
    command.hidden = false;
    say("Not recorded yet. Run this command in the project folder to record it.");
  });

  document.getElementById("copy").addEventListener("click", async () => {
    const pre = command.querySelector("pre");
    try {
      await navigator.clipboard.writeText(pre.textContent);
      say("Command copied. It is recorded once you run it.");
    } catch {
      getSelection().selectAllChildren(pre);
      say("Command selected. Press Ctrl+C to copy it.");
    }
  });
})();
