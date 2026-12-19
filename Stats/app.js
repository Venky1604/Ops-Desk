const $ = (id) => document.getElementById(id);
const make = (tag, text, cls) => {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
};
async function request(url, options = {}) {
  const response = await fetch(url, {...options, headers: {"Content-Type": "application/json", ...options.headers}});
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(typeof data.detail === "string" ? data.detail : "Request failed. Check the input or try again.");
  }
  return response.json();
}
async function refresh() {
  try {
    const rows = await request("/api/tickets?limit=200");
    $("openCount").textContent = rows.filter(t => t.status === "open").length;
    $("resolvedCount").textContent = rows.filter(t => t.status === "resolved").length;
    $("totalCount").textContent = rows.length;
    $("listMessage").textContent = "";
    const filter = $("filter").value, list = $("tickets");
    list.replaceChildren();
    const filtered = rows.filter(t => filter === "all" || filter === t.status);
    if (!filtered.length) list.append(make("div", "No tickets in this view.", "empty"));
    for (const ticket of filtered) {
      const article = make("article", undefined, "ticket");
      const head = make("div", undefined, "ticket-head");
      head.append(make("h3", ticket.title), make("span", "#" + ticket.id, "ticket-meta"));
      article.append(head, make("div", ticket.category + " · " + ticket.status, "ticket-meta"), make("p", ticket.description));
      const button = make("button", ticket.status === "open" ? "Resolve ticket" : "Reopen ticket", "secondary");
      button.addEventListener("click", async () => {
        button.disabled = true;
        try {
          await request("/api/tickets/" + ticket.id, {method: "PATCH", body: JSON.stringify({status: ticket.status === "open" ? "resolved" : "open"})});
          await refresh();
        } catch (e) { $("listMessage").textContent = e.message; button.disabled = false; }
      });
      article.append(button); list.append(article);
    }
  } catch (e) { $("listMessage").textContent = e.message; }
}
$("filter").addEventListener("change", refresh);
$("suggest").addEventListener("click", async () => {
  const btn = $("suggest");
  if (!$("description").reportValidity()) return;
  btn.disabled = true;
  try {
    const result = await request("/api/suggest", {method: "POST", body: JSON.stringify({description: $("description").value})});
    $("suggestion").textContent = "Suggested: " + result.category + " (experimental model score: " + result.model_score + "). Select or change the confirmed category before saving.";
  } catch (e) { $("suggestion").textContent = e.message; }
  finally { btn.disabled = false; }
});
$("ticketForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const btn = event.target.querySelector('button[type="submit"]');
  btn.disabled = true;
  try {
    await request("/api/tickets", {method: "POST", body: JSON.stringify({title: $("title").value, description: $("description").value, category: $("category").value})});
    event.target.reset();
    $("message").textContent = "Ticket created.";
    $("suggestion").textContent = "The model provides a suggestion. A human must confirm or change it.";
    await refresh();
  } catch (e) { $("message").textContent = e.message; }
  finally { btn.disabled = false; }
});
refresh();
