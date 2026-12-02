const params = new URLSearchParams(location.search);
const kind = params.get("view") || "seat-pricing";
const variant = params.get("variant") === "before" ? "before" : "after";
const screen = document.getElementById("screen");
const byId = (id) => document.getElementById(id);
const won = (n) => "₩" + n.toLocaleString("en-US");
const validHours = (n) => Number.isInteger(n) && n >= 1 && n <= 12;

const seats = [
  { name: "Standard", capacity: "1 person", rate: 2000 },
  { name: "Wide", capacity: "1 person", rate: 2500 },
  { name: "Duo", capacity: "2 people", rate: 5000 },
];

function seatPricing() {
  const form = screen.querySelector("form");
  const estimate = screen.querySelector(".estimate");
  const hours = byId("seat-hours");
  const rates = byId("rates");
  for (const seat of seats) {
    const row = document.createElement("label");
    row.className = "seat";
    row.innerHTML = `<input type="radio" name="seat" value="${seat.name}">
      <span class="seat-name">${seat.name}</span><span class="capacity">${seat.capacity}</span>
      <span class="rate">${won(seat.rate)} <small>/ hour</small></span>`;
    rates.append(row);
  }
  rates.querySelector('[value="Duo"]').checked = true;
  function selected() {
    return seats.find((seat) => seat.name === form.elements.seat.value);
  }
  function calculate() {
    byId("seat-total").textContent = validHours(hours.valueAsNumber)
      ? won(selected().rate * hours.valueAsNumber) : "Enter 1–12 hours";
  }
  hours.oninput = calculate;
  form.onsubmit = (event) => {
    event.preventDefault();
    form.hidden = true;
    estimate.hidden = false;
    byId("selected-seat").textContent = selected().name + " · " + selected().capacity;
    calculate();
    byId("selected-seat").focus();
  };
  byId("back-seats").onclick = () => {
    estimate.hidden = true;
    form.hidden = false;
    form.querySelector(":checked").focus();
  };
}

function exceptionTriage() {
  const shipments = [
    ["EX-184", "Dock conflict", 42, "Use dock B", "Dock B assigned"],
    ["EX-206", "Seal check", 27, "Accept seal", "Seal accepted"],
    ["EX-052", "Bay offline", 18, "Use bay C", "Bay C assigned"],
    ["EX-319", "Dispatch hold", 9, "Clear hold", "Hold cleared"],
    ["EX-401", "Label check", 3, "Accept label", "Label accepted"],
    ["EX-127", "Ready", 2, "", "Ready"],
  ];
  const resolved = new Set();
  const filter = byId("filter");
  const undo = byId("undo");
  let last = null;
  function render() {
    const rows = byId("shipments");
    rows.replaceChildren();
    for (const [id, issue, age, action, result] of shipments) {
      const open = Boolean(action) && !resolved.has(id);
      if (filter.checked && !open) continue;
      const row = rows.insertRow();
      row.dataset.shipment = id;
      row.innerHTML = `<th scope="row">${id}</th><td class="issue">${open ? issue : result}</td>
        <td class="age">${age} min</td><td class="action"></td>`;
      if (!open) continue;
      const button = document.createElement("button");
      button.textContent = action;
      button.setAttribute("aria-label", action + " for " + id);
      row.lastElementChild.append(button);
      button.onclick = () => {
        last = id;
        resolved.add(id);
        render();
        byId("shipment-feedback").textContent = id + " · " + result;
        undo.hidden = false;
        undo.focus();
      };
    }
  }
  filter.onchange = render;
  undo.onclick = () => {
    resolved.delete(last);
    render();
    byId("shipment-feedback").textContent = last + " restored.";
    undo.hidden = true;
    screen.querySelector('[data-shipment="' + last + '"] button').focus();
    last = null;
  };
  render();
}

function reservationReview() {
  const duo = seats.find((seat) => seat.name === "Duo");
  const form = byId("edit-duration");
  const hours = byId("duration");
  let saved = 2;
  function calculate(showError = false) {
    const valid = validHours(hours.valueAsNumber);
    byId("draft-price").textContent = valid ? won(duo.rate * hours.valueAsNumber) : "—";
    byId("duration-error").textContent = !valid && showError ? "Enter a whole number from 1 to 12." : "";
    hours.setAttribute("aria-invalid", String(!valid && showError));
    return valid;
  }
  function close() {
    form.hidden = true;
    byId("summary").hidden = false;
    byId("edit").focus();
  }
  byId("edit").onclick = () => {
    byId("reservation-feedback").textContent = "";
    byId("summary").hidden = true;
    form.hidden = false;
    hours.value = saved;
    calculate();
    hours.focus();
  };
  hours.oninput = () => calculate(hours.getAttribute("aria-invalid") === "true");
  byId("cancel").onclick = close;
  form.onsubmit = (event) => {
    event.preventDefault();
    if (!calculate(true)) {
      hours.focus();
      return;
    }
    saved = hours.valueAsNumber;
    byId("saved-hours").textContent = saved + (saved === 1 ? " hour" : " hours");
    byId("saved-price").textContent = won(duo.rate * saved);
    close();
    byId("reservation-feedback").textContent = "Duration updated in this example.";
  };
}

const fixtures = { "seat-pricing": seatPricing, "exception-triage": exceptionTriage, "reservation-review": reservationReview };
if (Object.hasOwn(fixtures, kind)) {
  document.body.classList.add(kind, variant);
  screen.append(byId(kind).content.cloneNode(true));
  document.title = screen.querySelector("h1").textContent + " · " + variant;
  fixtures[kind]();
} else {
  screen.textContent = "Unknown calibration view.";
}
