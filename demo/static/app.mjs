const $ = id => document.getElementById(id);
const select = $("sample");
const form = $("sample-form");

function display(result) {
  const { locations, lines, size } = result;
  $("lines").replaceChildren(...lines.map(line => {
    const item = document.createElement("li");
    item.textContent = line;
    item.lang = result.language === "spa" ? "es" : "en";
    return item;
  }));
  const items = [];
  const markers = [];
  const buttons = [];
  for (const location of locations) {
    const { box } = location;
    const marker = document.createElement("span");
    marker.className = "box";
    marker.style.left = `${100 * box.x / size.width}%`;
    marker.style.top = `${100 * box.y / size.height}%`;
    marker.style.width = `${100 * box.width / size.width}%`;
    marker.style.height = `${100 * box.height / size.height}%`;
    markers.push(marker);

    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary";
    button.textContent = `${location.name} · line ${location.line}`;
    button.setAttribute("aria-pressed", "false");
    buttons.push(button);
    button.addEventListener("click", () => {
      const active = button.getAttribute("aria-pressed") !== "true";
      for (const current of buttons) current.setAttribute("aria-pressed", "false");
      for (const current of markers) current.classList.remove("active");
      button.setAttribute("aria-pressed", String(active));
      marker.classList.toggle("active", active);
    });
    item.append(button);
    items.push(item);
  }
  if (!items.length) {
    const empty = document.createElement("li");
    empty.textContent = "No gazetteer entries matched the recognized text.";
    items.push(empty);
  }
  $("locations").replaceChildren(...items);
  $("boxes").replaceChildren(...markers);
}

async function extract() {
  const id = select.value;
  const submit = form.querySelector("button");
  select.disabled = true;
  submit.disabled = true;
  $("document").src = `/samples/${id}`;
  $("document").alt = `Synthetic document: ${select.selectedOptions[0].textContent}`;
  $("status").textContent = "Extracting text…";
  for (const list of ["lines", "locations", "boxes"]) $(list).replaceChildren();
  try {
    const response = await fetch(`/api/documents/${id}`);
    if (!response.ok) throw new Error("Could not run extraction. Check Tesseract and the model setup.");
    const result = await response.json();
    display(result);
    $("status").textContent = `Extracted ${result.lines.length} lines and found ${result.locations.length} locations.`;
  } catch (error) {
    $("status").textContent = error.message;
  } finally {
    select.disabled = false;
    submit.disabled = false;
  }
}
form.addEventListener("submit", event => {
  event.preventDefault();
  extract();
});
extract();
