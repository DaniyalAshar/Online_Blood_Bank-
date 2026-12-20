
"use strict";

const API = "/api";

async function apiRequest(path, options = {}) {
  const response = await fetch(API + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers
    }
  });

  const result = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(result.error || "Something went wrong.");
  }

  return result;
}

function showStatus(elementId, message, type = "") {
  const element = document.getElementById(elementId);
  element.textContent = message;
  element.className = "status " + type;
}

function formDataObject(form) {
  return Object.fromEntries(new FormData(form).entries());
}

// Show selected donor's full profile
async function showDonorProfile(donorId, results) {
  let profile = document.getElementById("donor-profile");

  if (!profile) {
    profile = document.createElement("section");
    profile.id = "donor-profile";
    profile.className = "donor-profile";
    results.appendChild(profile);
  }

  profile.replaceChildren();

  const heading = document.createElement("h2");
  heading.textContent = "Donor Information";

  const loading = document.createElement("p");
  loading.textContent = "Loading donor details...";

  profile.append(heading, loading);
  profile.scrollIntoView({ behavior: "smooth", block: "nearest" });

  try {
    const data = await apiRequest(
      "/donor?id=" + encodeURIComponent(donorId)
    );

    const donor = data.donor;

    if (!donor) {
      throw new Error("Donor information not found.");
    }

    profile.replaceChildren();

    const title = document.createElement("h2");
    title.textContent = "Donor Information";

    function addDetail(label, value) {
      const item = document.createElement("p");

      const strong = document.createElement("strong");
      strong.textContent = label + ": ";

      const span = document.createElement("span");
      span.textContent = value || "Not available";

      item.append(strong, span);
      profile.appendChild(item);
    }

    profile.appendChild(title);
    addDetail("Full Name", donor.name);
    addDetail("Blood Group", donor.blood_group);
    addDetail("City", donor.city);

    if (donor.phone) {
      addDetail("Mobile Number", donor.phone);
    } else {
      addDetail("Mobile Number", "Donor has not made their number public");
    }

  } catch (error) {
    profile.replaceChildren();

    const message = document.createElement("p");
    message.textContent = error.message;
    profile.appendChild(message);
  }
}

// Search donors
document.getElementById("search-form").addEventListener(
  "submit",
  async function (event) {
    event.preventDefault();

    const group = document.getElementById("search-group").value;
    const city = document.getElementById("search-city").value.trim();
    const results = document.getElementById("donor-results");

    results.replaceChildren();
    showStatus("search-status", "Searching donors...");

    try {
      const params = new URLSearchParams({ group, city });
      const data = await apiRequest("/blood?" + params.toString());

      if (!data.donors || data.donors.length === 0) {
        showStatus("search-status", "No matching donors found.");
        return;
      }

      showStatus(
        "search-status",
        data.donors.length + " donor(s) found.",
        "success"
      );

      data.donors.forEach(function (donor) {
        const card = document.createElement("article");
        card.className = "donor-card";
        card.tabIndex = 0;
        card.setAttribute("role", "button");
        card.setAttribute("aria-label", "View details of " + donor.name);

        const badge = document.createElement("div");
        badge.className = "blood-badge";
        badge.textContent = donor.blood_group;

        const name = document.createElement("h3");
        name.textContent = donor.name;

        const location = document.createElement("p");
        location.textContent = "📍 " + donor.city;

        const hint = document.createElement("small");
        hint.textContent = "Click to view full details";

        card.append(badge, name, location, hint);

        card.addEventListener("click", function () {
          showDonorProfile(donor.id, results);
        });

        card.addEventListener("keydown", function (event) {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            showDonorProfile(donor.id, results);
          }
        });

        results.appendChild(card);
      });

    } catch (error) {
      showStatus("search-status", error.message, "error");
    }
  }
);

// Register donor
document.getElementById("donor-form").addEventListener(
  "submit",
  async function (event) {
    event.preventDefault();

    const form = event.currentTarget;
    const button = form.querySelector("button[type='submit']");
    const payload = formDataObject(form);

    button.disabled = true;
    showStatus("donor-status", "Registering donor...");

    try {
      const result = await apiRequest("/donors", {
        method: "POST",
        body: JSON.stringify(payload)
      });

      showStatus("donor-status", result.message, "success");
      form.reset();

      document.getElementById("search-form").requestSubmit();

    } catch (error) {
      showStatus("donor-status", error.message, "error");

    } finally {
      button.disabled = false;
    }
  }
);

// Submit blood request
document.getElementById("request-form").addEventListener(
  "submit",
  async function (event) {
    event.preventDefault();

    const form = event.currentTarget;
    const button = form.querySelector("button[type='submit']");
    const payload = formDataObject(form);
    payload.units = Number(payload.units);

    button.disabled = true;
    showStatus("request-status", "Submitting request...");

    try {
      const result = await apiRequest("/requests", {
        method: "POST",
        body: JSON.stringify(payload)
      });

      showStatus("request-status", result.message, "success");
      form.reset();

    } catch (error) {
      showStatus("request-status", error.message, "error");

    } finally {
      button.disabled = false;
    }
  }
);
