const form = document.querySelector("#tripForm");
const results = document.querySelector("#results");
const formError = document.querySelector("#formError");
const submitButton = document.querySelector("#submitButton");
const dateStart = form.elements.start_date;
const dateEnd = form.elements.end_date;
let lastRequest = null;
let lastPlan = null;

const today = new Date();
const toDateInput = (date) => {
  const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return localDate.toISOString().slice(0, 10);
};
dateStart.min = toDateInput(today);
dateEnd.min = toDateInput(today);
dateStart.addEventListener("change", () => {
  dateEnd.min = dateStart.value || toDateInput(today);
  if (dateEnd.value && dateEnd.value <= dateStart.value) dateEnd.value = "";
});

document.querySelector("#menuToggle").addEventListener("click", (event) => {
  const navigation = document.querySelector("#navigation");
  const open = navigation.classList.toggle("open");
  event.currentTarget.setAttribute("aria-expanded", String(open));
});
document.querySelectorAll(".navigation a").forEach((link) => {
  link.addEventListener("click", () => {
    document.querySelector("#navigation").classList.remove("open");
    document.querySelector("#menuToggle").setAttribute("aria-expanded", "false");
  });
});

function clearErrors() {
  form.querySelectorAll(".field-error").forEach((node) => { node.textContent = ""; });
  form.querySelectorAll("[aria-invalid='true']").forEach((node) => node.removeAttribute("aria-invalid"));
  formError.textContent = "";
}

function validateForm() {
  clearErrors();
  let valid = true;
  const fields = ["origin", "destination", "start_date", "end_date", "budget", "travelers"];
  fields.forEach((name) => {
    const input = form.elements[name];
    if (input.required && !input.value.trim()) {
      input.setAttribute("aria-invalid", "true");
      input.parentElement.querySelector(".field-error").textContent = "This field is required.";
      valid = false;
    }
  });
  if (dateStart.value && dateEnd.value && dateEnd.value <= dateStart.value) {
    dateEnd.setAttribute("aria-invalid", "true");
    dateEnd.parentElement.querySelector(".field-error").textContent = "Choose an end date after your start date.";
    valid = false;
  }
  const budget = Number(form.elements.budget.value);
  if (form.elements.budget.value && (!Number.isFinite(budget) || budget < 1000 || budget > 100000000)) {
    form.elements.budget.setAttribute("aria-invalid", "true");
    form.elements.budget.parentElement.querySelector(".field-error").textContent = "Enter an amount between ₹1,000 and ₹10,00,00,000.";
    valid = false;
  }
  const travelers = Number(form.elements.travelers.value);
  if (form.elements.travelers.value && (!Number.isInteger(travelers) || travelers < 1 || travelers > 20)) {
    form.elements.travelers.setAttribute("aria-invalid", "true");
    form.elements.travelers.parentElement.querySelector(".field-error").textContent = "Enter 1 to 20 travelers.";
    valid = false;
  }
  return valid;
}

const rupees = (amount) => `₹${Number(amount).toLocaleString("en-IN")}`;
const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (char) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
}[char]));

function renderPlan(plan) {
  document.querySelector("#agentRow").innerHTML = plan.agents.map((agent, index) => `
    <li class="agent-step">
      <span class="agent-step-number">${String(index + 1).padStart(2, "0")}</span>
      <div class="agent-step-copy">
        <strong>${escapeHtml(agent.name)}</strong>
        <span>${escapeHtml(agent.detail)}</span>
        <small class="agent-step-status">${escapeHtml(agent.status)}</small>
      </div>
    </li>
  `).join("");
  const costs = plan.costs;
  const percentage = Math.min(100, Math.round((costs.total / plan.budget) * 100));
  const itinerary = plan.itinerary.map((day) => `
    <div class="day-card">
      <span class="day-number">${day.day}</span><h4>Day ${day.day}</h4>
      <p class="activity"><b>MORNING</b>${escapeHtml(day.morning)}</p>
      <p class="activity"><b>AFTERNOON</b>${escapeHtml(day.afternoon)}</p>
      <p class="activity"><b>EVENING</b>${escapeHtml(day.evening)}</p>
    </div>`).join("");
  const hotels = plan.hotels.map((hotel) => `
    <div class="hotel-item ${hotel.selected ? "selected" : ""}">
      <div><strong>${escapeHtml(hotel.name)}</strong><small>${escapeHtml(hotel.tier)} · ★ ${hotel.rating}${hotel.selected ? " · Your preference" : ""}</small></div>
      <div class="hotel-price">${rupees(hotel.price_per_room_per_night)}<small>room / night</small></div>
    </div>`).join("");
  document.querySelector("#planContent").innerHTML = `
    <div class="plan-layout">
      <div>
        <article class="plan-card">
          <div class="destination-summary"><div><div class="eyebrow">YOUR DESTINATION · ${plan.nights} NIGHTS</div><h3>${escapeHtml(plan.destination.name)}${plan.destination.region ? `, ${escapeHtml(plan.destination.region)}` : ""}</h3><p>${escapeHtml(plan.destination.description)}</p><div class="suggestions">${plan.destination.attractions.map((item) => `<span class="suggestion-pill">${escapeHtml(item)}</span>`).join("")}</div></div><span class="budget-status ${plan.within_budget ? "" : "over"}">${plan.within_budget ? "Within budget" : "Over budget"}</span></div>
          <div class="cost-list">
            <div class="cost-line"><span>Transportation</span><strong>${rupees(costs.transportation)}</strong></div>
            <div class="cost-line"><span>Accommodation</span><strong>${rupees(costs.accommodation)}</strong></div>
            <div class="cost-line"><span>Food & dining</span><strong>${rupees(costs.food)}</strong></div>
            <div class="cost-line"><span>Sightseeing & activities</span><strong>${rupees(costs.sightseeing)}</strong></div>
            <div class="cost-line total"><span>Estimated trip total</span><strong>${rupees(costs.total)}</strong></div>
          </div>
          <div class="budget-track"><span class="${plan.within_budget ? "" : "over"}" style="width:${percentage}%"></span></div>
          <div class="budget-meta"><span>Budget ${rupees(plan.budget)}</span><strong>${costs.remaining >= 0 ? `${rupees(costs.remaining)} left` : `${rupees(Math.abs(costs.remaining))} over`}</strong></div>
        </article>
        <article class="plan-card itinerary"><h3>Your day-by-day</h3>${itinerary}</article>
      </div>
      <div>
        <article class="plan-card hotel-card"><h3>Stay your way</h3><div class="hotel-list">${hotels}</div><div class="sample-notice">Sample accommodation options and nightly estimates only. Names, prices, ratings, availability and suitability are not verified; check directly before booking.</div></article>
        <article class="plan-card tips-card"><h3>A few things to know</h3><ul>${plan.tips.map((tip) => `<li>${escapeHtml(tip)}</li>`).join("")}</ul><div class="sample-notice">${escapeHtml(plan.notice)}</div></article>
      </div>
    </div>`;
  results.classList.remove("hidden");
}

async function requestPlan(payload) {
  submitButton.disabled = true;
  submitButton.innerHTML = "Your agents are thinking <span>✳</span>";
  formError.textContent = "";
  try {
    const response = await fetch("/api/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) {
      if (result.errors) {
        Object.entries(result.errors).forEach(([name, message]) => {
          const field = form.elements[name];
          if (field) {
            field.setAttribute("aria-invalid", "true");
            field.parentElement.querySelector(".field-error").textContent = message;
          }
        });
        formError.textContent = "Please check the highlighted details and try again.";
        return;
      }
      throw new Error(result.error || "We couldn't create your plan.");
    }
    lastPlan = result;
    renderPlan(result);
    results.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    formError.textContent = error.message || "Something went wrong. Please try again.";
  } finally {
    submitButton.disabled = false;
    submitButton.innerHTML = 'Bring my trip to life <span>↗</span>';
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!validateForm()) {
    formError.textContent = "A couple of details need your attention.";
    return;
  }
  lastRequest = Object.fromEntries(new FormData(form).entries());
  requestPlan(lastRequest);
});
document.querySelector("#regenerateButton").addEventListener("click", () => {
  if (lastRequest) requestPlan(lastRequest);
});
document.querySelector("#downloadButton").addEventListener("click", () => {
  if (lastPlan) window.print();
});
