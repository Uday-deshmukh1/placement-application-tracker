let token = "";
let state = {};
const $ = (selector) => document.querySelector(selector);
const el = (tag, value, className) => {
  const n = document.createElement(tag);
  if (value !== undefined) n.textContent = value;
  if (className) n.className = className;
  return n;
};
function notice(message, error = false) {
  $("#notice").textContent = message;
  $("#notice").className = error ? "error" : "";
}
function button(label, action, className = "secondary") {
  const b = el("button", label, className);
  b.type = "button";
  b.onclick = async () => {
    b.disabled = true;
    try {
      await action();
    } catch (e) {
      notice(e.message, true);
    } finally {
      b.disabled = false;
    }
  };
  return b;
}
function item(title, detail, tag = "") {
  const n = el("article", undefined, "item");
  n.append(el("h3", title));
  if (tag) n.append(el("span", tag, "tag"));
  n.append(el("p", detail));
  return n;
}
function empty(target, message) {
  target.replaceChildren(el("p", message, "empty"));
}
function stats(values) {
  const target = $("#stats");
  target.replaceChildren();
  for (const [label, value] of values) {
    const n = el("div", undefined, "stat");
    n.append(el("strong", String(value)), el("span", label));
    target.append(n);
  }
}
function download(name, value) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], { type: "application/json" }),
  );
  const a = el("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function api(payload) {
  const response = await fetch("/api/action", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-App-Token": token },
    body: JSON.stringify(payload),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Request failed");
  state = body.data;
  render();
  return body.result;
}
function form(selector, action) {
  $(selector).onsubmit = async (event) => {
    event.preventDefault();
    const f = event.currentTarget;
    const submit = f.querySelector("[type=submit]");
    submit.disabled = true;
    try {
      await action(Object.fromEntries(new FormData(f)));
      notice("Done.");
    } catch (e) {
      notice(e.message, true);
    } finally {
      submit.disabled = false;
    }
  };
}
async function start() {
  try {
    const response = await fetch("/api/state");
    if (!response.ok) throw new Error("Could not load local data.");
    const body = await response.json();
    token = body.token;
    state = body.data;
    render();
  } catch (e) {
    notice(e.message, true);
  }
}

function render() {
  const apps = state.applications;
  const overdue = (a) =>
    a.follow_up < state.today && !["Offer", "Rejected"].includes(a.stage);
  stats([
    ["Applications", apps.length],
    ["Interviews", apps.filter((a) => a.stage === "Interview").length],
    ["Overdue follow-ups", apps.filter(overdue).length],
  ]);
  const query = $("#search").value.toLowerCase();
  const matches = apps.filter(
    (a) =>
      (a.company + " " + a.role).toLowerCase().includes(query) &&
      ($("#filter").value === "All" || a.stage === $("#filter").value),
  );
  const list = $("#list");
  list.replaceChildren();
  if (!matches.length)
    return empty(
      list,
      "No applications yet, or no matches. Add an application to begin.",
    );
  for (const a of matches) {
    const n = item(
      a.company + " / " + a.role,
      "Follow up: " +
        a.follow_up +
        (overdue(a) ? " · Overdue" : "") +
        "\n" +
        a.notes,
      a.stage,
    );
    n.append(
      button("Edit", () => {
        for (const key of [
          "id",
          "company",
          "role",
          "stage",
          "follow_up",
          "notes",
        ])
          $("#" + key).value = a[key];
        $("#company").focus();
      }),
      button(
        "Delete",
        async () => {
          if (confirm("Delete this application?"))
            await api({ action: "delete", id: a.id });
        },
        "danger",
      ),
    );
    list.append(n);
  }
}
form("#application-form", async (data) => {
  await api({ ...data, action: "save" });
  $("#application-form").reset();
  $("#id").value = "";
});
$("#reset").onclick = () => {
  $("#application-form").reset();
  $("#id").value = "";
};
$("#search").oninput = render;
$("#filter").onchange = render;
$("#export").onclick = () => download("applications.json", state.applications);
start();
