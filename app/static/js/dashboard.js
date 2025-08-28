/**
 * Dashboard JavaScript functionality
 */

// Function to update transaction dropdown based on selected station
function updateTransactionDropdown() {
  const stationSelect = document.querySelector('select[name="chargeBoxId"]');
  const transactionSelect = document.querySelector(
    'select[name="transactionId"]'
  );

  if (!stationSelect || !transactionSelect) return;

  const selectedStation = stationSelect.value;

  // Clear current options
  transactionSelect.innerHTML =
    '<option value="">Select Active Transaction</option>';

  if (!selectedStation) return;

  // Show loading state
  transactionSelect.innerHTML =
    '<option value="">Loading transactions...</option>';

  // Fetch transactions for the selected station
  fetch("/api/transactions/" + selectedStation)
    .then((response) => response.json())
    .then((data) => {
      if (data.error) {
        console.error("Error fetching transactions:", data.error);
        transactionSelect.innerHTML =
          '<option value="">Error loading transactions</option>';
        return;
      }

      // Clear loading state
      transactionSelect.innerHTML =
        '<option value="">Select Active Transaction</option>';

      if (data.length === 0) {
        transactionSelect.innerHTML =
          '<option value="">No active transactions found</option>';
        return;
      }

      data.forEach((tx, index) => {
        const option = document.createElement("option");
        option.value = tx.transactionId;
        option.textContent =
          tx.transactionId.substring(0, 8) + "... (" + tx.stationId + ")";
        transactionSelect.appendChild(option);

        // Auto-select the first transaction
        if (index === 0) {
          transactionSelect.value = tx.transactionId;
        }
      });
    })
    .catch((error) => {
      console.error("Error:", error);
      transactionSelect.innerHTML =
        '<option value="">Error loading transactions</option>';
    });
}

// Function to update charger status when station is selected
function updateChargerStatus() {
  const stationSelect = document.getElementById("remote-chargebox-select");
  const statusInput = document.getElementById("remote-charger-status");

  if (!stationSelect || !statusInput) return;

  const selectedStation = stationSelect.value;

  if (!selectedStation) {
    statusInput.value = "Unknown";
    return;
  }

  // Show loading state
  statusInput.value = "Loading...";

  // Fetch charger status for the selected station
  fetch("/api/charger-status/" + selectedStation)
    .then((response) => response.json())
    .then((data) => {
      if (data.error) {
        console.error("Error fetching charger status:", data.error);
        statusInput.value = "Error";
        return;
      }

      statusInput.value = data.status || "Unknown";

      // Also update the transaction dropdown for this station
      updateTransactionDropdown();
    })
    .catch((error) => {
      console.error("Error:", error);
      statusInput.value = "Error";
    });
}

// Advanced operations form validation
function setFormValues(functionType) {
  const stationSelect = document.getElementById("advanced-station-select");
  const evseInput = document.getElementById("advanced-evse-input");

  const selectedStation = stationSelect.value;
  const selectedEvse = evseInput.value;

  if (!selectedStation) {
    alert("Please select a Station ID first");
    return false;
  }

  if (!selectedEvse) {
    alert("Please enter an EVSE ID first");
    return false;
  }

  // Set the hidden form values
  document.getElementById(functionType + "-station").value = selectedStation;
  document.getElementById(functionType + "-evse").value = selectedEvse;

  return true;
}

// Profile functions
function addProfilePeriod() {
  const tbody = document.getElementById("profile-periods-tbody");
  const row = tbody.insertRow();
  row.innerHTML = `
        <td><input type="number" class="form-control form-control-sm" value="0" min="0"></td>
        <td><input type="number" class="form-control form-control-sm" value="0" step="0.1"></td>
        <td><button type="button" class="btn btn-danger btn-sm" onclick="this.closest('tr').remove()">Remove</button></td>
    `;
}

function removeProfilePeriod() {
  const tbody = document.getElementById("profile-periods-tbody");
  const selectedRows = tbody.querySelectorAll("tr:has(input:checked)");
  selectedRows.forEach((row) => row.remove());
}

function setProfileStartNow() {
  const now = new Date();
  document.getElementById("profile-start-date").value = now
    .toISOString()
    .split("T")[0];
  document.getElementById("profile-start-hour").value = now.getHours();
  document.getElementById("profile-start-min").value = now.getMinutes();
  document.getElementById("profile-start-sec").value = now.getSeconds();
}

function setProfileEndNow() {
  const now = new Date();
  document.getElementById("profile-end-date").value = now
    .toISOString()
    .split("T")[0];
  document.getElementById("profile-end-hour").value = now.getHours();
  document.getElementById("profile-end-min").value = now.getMinutes();
  document.getElementById("profile-end-sec").value = now.getSeconds();
}

function getProfilePeriods() {
  const tbody = document.getElementById("profile-periods-tbody");
  const periods = [];
  const rows = tbody.querySelectorAll("tr");
  rows.forEach((row) => {
    const inputs = row.querySelectorAll("input");
    if (inputs.length >= 2) {
      const startPeriod = parseInt(inputs[0].value) || 0;
      const limit = parseFloat(inputs[1].value) || 0;
      periods.push({ startPeriod, limit });
    }
  });
  return periods;
}

function getProfileSchedule() {
  const startDate = document.getElementById("profile-start-date").value;
  const startHour = document.getElementById("profile-start-hour").value;
  const startMin = document.getElementById("profile-start-min").value;
  const startSec = document.getElementById("profile-start-sec").value;

  const endDate = document.getElementById("profile-end-date").value;
  const endHour = document.getElementById("profile-end-hour").value;
  const endMin = document.getElementById("profile-end-min").value;
  const endSec = document.getElementById("profile-end-sec").value;

  let startSchedule = null;
  let endSchedule = null;

  if (startDate && startHour !== "" && startMin !== "" && startSec !== "") {
    const startDt = new Date(startDate);
    startDt.setHours(parseInt(startHour) || 0);
    startDt.setMinutes(parseInt(startMin) || 0);
    startDt.setSeconds(parseInt(startSec) || 0);
    startSchedule = startDt.toISOString();
  }

  if (endDate && endHour !== "" && endMin !== "" && endSec !== "") {
    const endDt = new Date(endDate);
    endDt.setHours(parseInt(endHour) || 0);
    endDt.setMinutes(parseInt(endMin) || 0);
    endDt.setSeconds(parseInt(endSec) || 0);
    endSchedule = endDt.toISOString();
  }

  return { startSchedule, endSchedule };
}

function setProfile() {
  const stationId = document.getElementById("profile-station-select").value;
  const evseId = document.getElementById("profile-evse-input").value;
  const transactionId = document.getElementById(
    "profile-transaction-select"
  ).value;
  const purpose = document.getElementById("profile-purpose-select").value;
  const rateUnit = document.getElementById("profile-rate-unit-select").value;
  const profileKind = document.getElementById("profile-kind-select").value;
  const recurrency = document.getElementById("profile-recurrency-select").value;

  if (!stationId) {
    alert("Please select a Station ID");
    return;
  }

  const periods = getProfilePeriods();
  if (periods.length === 0) {
    alert("Please add at least one charging period");
    return;
  }

  const schedule = getProfileSchedule();

  // Set form values
  document.getElementById("set-profile-station").value = stationId;
  document.getElementById("set-profile-evse").value = evseId;
  document.getElementById("set-profile-transaction").value = transactionId;
  document.getElementById("set-profile-purpose").value = purpose;
  document.getElementById("set-profile-rate-unit").value = rateUnit;
  document.getElementById("set-profile-kind").value = profileKind;
  document.getElementById("set-profile-recurrency").value = recurrency;
  document.getElementById("set-profile-start").value =
    schedule.startSchedule || "";
  document.getElementById("set-profile-end").value = schedule.endSchedule || "";
  document.getElementById("set-profile-periods").value =
    JSON.stringify(periods);

  // Submit form
  document.getElementById("set-profile-form").submit();
}

function clearProfile() {
  const stationId = document.getElementById("profile-station-select").value;
  const evseId = document.getElementById("profile-evse-input").value;
  const transactionId = document.getElementById(
    "profile-transaction-select"
  ).value;
  const purpose = document.getElementById("profile-purpose-select").value;

  if (!stationId) {
    alert("Please select a Station ID");
    return;
  }

  // Set form values
  document.getElementById("clear-profile-station").value = stationId;
  document.getElementById("clear-profile-evse").value = evseId;
  document.getElementById("clear-profile-transaction").value = transactionId;
  document.getElementById("clear-profile-purpose").value = purpose;

  // Submit form
  document.getElementById("clear-profile-form").submit();
}

function startTransactionWithProfile() {
  const stationId = document.getElementById("profile-station-select").value;
  const evseId = document.getElementById("profile-evse-input").value;
  const idToken = document.getElementById("profile-idtoken-select").value;
  const remoteStartId = document.getElementById(
    "profile-remote-start-input"
  ).value;
  const purpose = document.getElementById("profile-purpose-select").value;
  const rateUnit = document.getElementById("profile-rate-unit-select").value;
  const profileKind = document.getElementById("profile-kind-select").value;
  const recurrency = document.getElementById("profile-recurrency-select").value;

  if (!stationId) {
    alert("Please select a Station ID");
    return;
  }

  if (!idToken) {
    alert("Please select an ID Token");
    return;
  }

  const periods = getProfilePeriods();
  if (periods.length === 0) {
    alert("Please add at least one charging period");
    return;
  }

  const schedule = getProfileSchedule();

  // Set form values
  document.getElementById("start-with-profile-station").value = stationId;
  document.getElementById("start-with-profile-evse").value = evseId;
  document.getElementById("start-with-profile-idtoken").value = idToken;
  document.getElementById("start-with-profile-remote-start").value =
    remoteStartId;
  document.getElementById("start-with-profile-purpose").value = purpose;
  document.getElementById("start-with-profile-rate-unit").value = rateUnit;
  document.getElementById("start-with-profile-kind").value = profileKind;
  document.getElementById("start-with-profile-recurrency").value = recurrency;
  document.getElementById("start-with-profile-start").value =
    schedule.startSchedule || "";
  document.getElementById("start-with-profile-end").value =
    schedule.endSchedule || "";
  document.getElementById("start-with-profile-periods").value =
    JSON.stringify(periods);

  // Submit form
  document.getElementById("start-with-profile-form").submit();
}

function getProfileFromCharger() {
  const stationId = document.getElementById("profile-station-select").value;
  const evseId = document.getElementById("profile-evse-input").value;
  const purpose = document.getElementById("profile-purpose-select").value;

  if (!stationId) {
    alert("Please select a Station ID");
    return;
  }

  // Show loading state
  const button = event.target;
  const originalText = button.textContent;
  button.textContent = "Loading...";
  button.disabled = true;

  // Create form data
  const formData = new FormData();
  formData.append("stationId", stationId);
  formData.append("evseId", evseId);
  formData.append("purpose", purpose);

  // Call the backend API
  fetch("/op/get-charging-profiles", {
    method: "POST",
    body: formData,
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        const schedule = data.schedule;

        // Clear existing periods
        const tbody = document.getElementById("profile-periods-tbody");
        tbody.innerHTML = "";

        // Parse and load charging schedule periods
        let periods = [];
        const periodsJson = schedule.chargingSchedulePeriod;
        if (typeof periodsJson === "string") {
          periods = JSON.parse(periodsJson);
        } else if (Array.isArray(periodsJson)) {
          periods = periodsJson;
        }

        // Load periods into the table
        periods.forEach((period) => {
          if (period.startPeriod !== undefined && period.limit !== undefined) {
            const row = tbody.insertRow();
            row.innerHTML = `
            <td><input type="number" class="form-control form-control-sm" value="${period.startPeriod}" min="0"></td>
            <td><input type="number" class="form-control form-control-sm" value="${period.limit}" step="0.1"></td>
            <td><button type="button" class="btn btn-danger btn-sm" onclick="this.closest('tr').remove()">Remove</button></td>
          `;
          }
        });

        // Set other profile parameters
        if (schedule.chargingRateUnit) {
          document.getElementById("profile-rate-unit-select").value =
            schedule.chargingRateUnit;
        }

        if (schedule.chargingProfilePurpose) {
          document.getElementById("profile-purpose-select").value =
            schedule.chargingProfilePurpose;
        }

        if (schedule.chargingProfileKind) {
          document.getElementById("profile-kind-select").value =
            schedule.chargingProfileKind;
        }

        if (schedule.recurrencyKind) {
          document.getElementById("profile-recurrency-select").value =
            schedule.recurrencyKind;
        }

        // Set start schedule if available
        if (schedule.startSchedule) {
          const startDt = new Date(schedule.startSchedule);
          document.getElementById("profile-start-date").value = startDt
            .toISOString()
            .split("T")[0];
          document.getElementById("profile-start-hour").value =
            startDt.getHours();
          document.getElementById("profile-start-min").value =
            startDt.getMinutes();
          document.getElementById("profile-start-sec").value =
            startDt.getSeconds();
        }

        // Set end schedule if available (calculate from start + duration)
        if (schedule.startSchedule && schedule.duration) {
          const startDt = new Date(schedule.startSchedule);
          const endDt = new Date(startDt.getTime() + schedule.duration * 1000);
          document.getElementById("profile-end-date").value = endDt
            .toISOString()
            .split("T")[0];
          document.getElementById("profile-end-hour").value = endDt.getHours();
          document.getElementById("profile-end-min").value = endDt.getMinutes();
          document.getElementById("profile-end-sec").value = endDt.getSeconds();
        }

        alert(
          `Charging schedule loaded from station ${stationId}\nFound ${periods.length} charging periods`
        );
      } else {
        alert("Error loading schedule: " + (data.error || "Unknown error"));
      }
    })
    .catch((error) => {
      console.error("Error:", error);
      alert("Error loading schedule: " + error.message);
    })
    .finally(() => {
      // Restore button state
      button.textContent = originalText;
      button.disabled = false;
    });
}

function saveProfileSchedule() {
  const scheduleData = {
    purpose: document.getElementById("profile-purpose-select").value,
    rate_unit: document.getElementById("profile-rate-unit-select").value,
    profile_kind: document.getElementById("profile-kind-select").value,
    recurrency_kind: document.getElementById("profile-recurrency-select").value,
    start_schedule: getProfileSchedule().startSchedule,
    end_schedule: getProfileSchedule().endSchedule,
    periods: getProfilePeriods(),
  };

  const dataStr = JSON.stringify(scheduleData, null, 2);
  const dataBlob = new Blob([dataStr], { type: "application/json" });
  const url = URL.createObjectURL(dataBlob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "charging_schedule.json";
  link.click();
  URL.revokeObjectURL(url);
}

function loadProfileSchedule() {
  const input = document.createElement("input");
  input.type = "file";
  input.accept = ".json";
  input.onchange = function (e) {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = function (e) {
        try {
          const scheduleData = JSON.parse(e.target.result);

          // Load periods
          const tbody = document.getElementById("profile-periods-tbody");
          tbody.innerHTML = "";
          if (scheduleData.periods) {
            scheduleData.periods.forEach((period) => {
              const row = tbody.insertRow();
              row.innerHTML = `
                <td><input type="number" class="form-control form-control-sm" value="${period.startPeriod}" min="0"></td>
                <td><input type="number" class="form-control form-control-sm" value="${period.limit}" step="0.1"></td>
                <td><button type="button" class="btn btn-danger btn-sm" onclick="this.closest('tr').remove()">Remove</button></td>
              `;
            });
          }

          // Load other settings
          if (scheduleData.purpose)
            document.getElementById("profile-purpose-select").value =
              scheduleData.purpose;
          if (scheduleData.rate_unit)
            document.getElementById("profile-rate-unit-select").value =
              scheduleData.rate_unit;
          if (scheduleData.profile_kind)
            document.getElementById("profile-kind-select").value =
              scheduleData.profile_kind;
          if (scheduleData.recurrency_kind)
            document.getElementById("profile-recurrency-select").value =
              scheduleData.recurrency_kind;

          // Load start/end schedule
          if (scheduleData.start_schedule) {
            const startDt = new Date(scheduleData.start_schedule);
            document.getElementById("profile-start-date").value = startDt
              .toISOString()
              .split("T")[0];
            document.getElementById("profile-start-hour").value =
              startDt.getHours();
            document.getElementById("profile-start-min").value =
              startDt.getMinutes();
            document.getElementById("profile-start-sec").value =
              startDt.getSeconds();
          }

          if (scheduleData.end_schedule) {
            const endDt = new Date(scheduleData.end_schedule);
            document.getElementById("profile-end-date").value = endDt
              .toISOString()
              .split("T")[0];
            document.getElementById("profile-end-hour").value =
              endDt.getHours();
            document.getElementById("profile-end-min").value =
              endDt.getMinutes();
            document.getElementById("profile-end-sec").value =
              endDt.getSeconds();
          }

          alert("Schedule loaded successfully!");
        } catch (error) {
          alert("Error loading schedule: " + error.message);
        }
      };
      reader.readAsText(file);
    }
  };
  input.click();
}

function refreshMeterValues() {
  console.log("refreshMeterValues called");
  const stationSelect = document.getElementById("meter-station-select");
  const tableBody = document.getElementById("meter-values-body");

  if (!stationSelect || !tableBody) {
    console.error("Required meter elements not found");
    return;
  }

  const selectedStation = stationSelect.value;
  console.log("selectedStation:", selectedStation);

  if (!selectedStation) {
    tableBody.innerHTML =
      '<tr><td colspan="8" class="text-center text-muted">Select a station to view meter values</td></tr>';
    return;
  }

  // Show loading state
  tableBody.innerHTML =
    '<tr><td colspan="8" class="text-center text-muted">Loading meter values...</td></tr>';

  // Fetch meter values for the selected station
  fetch("/api/meter-values/" + selectedStation)
    .then((response) => response.json())
    .then((data) => {
      console.log("Received meter data:", data);

      if (data.error) {
        console.error("Error fetching meter values:", data.error);
        tableBody.innerHTML =
          '<tr><td colspan="8" class="text-center text-danger">Error loading meter values</td></tr>';
        return;
      }

      if (!data || data.length === 0) {
        tableBody.innerHTML =
          '<tr><td colspan="8" class="text-center text-muted">No meter values found for this station</td></tr>';
        return;
      }

      // Clear and populate table
      tableBody.innerHTML = "";

      // Track latest values for current meter display
      let latestValues = {
        energy: "--",
        power: "--",
        current: "--",
        voltage_l1: "--",
        voltage_l2: "--",
        voltage_l3: "--",
      };

      data.forEach((item, index) => {
        try {
          // Parse sampled value JSON
          const sampledValue =
            typeof item.sampledValue === "string"
              ? JSON.parse(item.sampledValue)
              : item.sampledValue;
          console.log("Parsed sampledValue:", sampledValue);

          // Extract values from the sampled value
          const energy = extractMeterValue(
            sampledValue,
            "Energy.Active.Import.Register",
            "Wh"
          );
          const power = extractMeterValue(
            sampledValue,
            "Power.Active.Import",
            "W"
          );
          const current = extractMeterValue(
            sampledValue,
            "Current.Import",
            "A"
          );
          const voltage_l1 = extractMeterValue(
            sampledValue,
            "Voltage",
            "V",
            "L1-N"
          );
          const voltage_l2 = extractMeterValue(
            sampledValue,
            "Voltage",
            "V",
            "L2-N"
          );
          const voltage_l3 = extractMeterValue(
            sampledValue,
            "Voltage",
            "V",
            "L3-N"
          );

          // Also try to get current values for each phase
          const current_l1 = extractMeterValue(
            sampledValue,
            "Current.Import",
            "A",
            "L1"
          );
          const current_l2 = extractMeterValue(
            sampledValue,
            "Current.Import",
            "A",
            "L2"
          );
          const current_l3 = extractMeterValue(
            sampledValue,
            "Current.Import",
            "A",
            "L3"
          );

          // Format values with appropriate decimal places
          const formatValue = (value, unit) => {
            if (value === null || value === undefined) return "--";
            const num = parseFloat(value);
            if (isNaN(num)) return "--";

            // Convert Wh to kWh for display
            if (unit === "Wh") {
              return (num / 1000).toFixed(3) + " kWh";
            }
            // Convert W to kW for display
            if (unit === "W") {
              return (num / 1000).toFixed(3) + " kW";
            }
            // Format other values to 2 decimal places
            return num.toFixed(2) + " " + unit;
          };

          console.log("Extracted values:", {
            energy,
            power,
            current,
            voltage_l1,
            voltage_l2,
            voltage_l3,
            current_l1,
            current_l2,
            current_l3,
          });

          // Update latest values (first item is most recent)
          if (index === 0) {
            // Use phase-specific current if available, otherwise use general current
            const displayCurrent =
              current_l1 || current_l2 || current_l3 || current;
            latestValues = {
              energy: formatValue(energy, "Wh"),
              power: formatValue(power, "W"),
              current: formatValue(displayCurrent, "A"),
              voltage_l1: formatValue(voltage_l1, "V"),
              voltage_l2: formatValue(voltage_l2, "V"),
              voltage_l3: formatValue(voltage_l3, "V"),
            };
          }

          // Format timestamp
          const timestamp = new Date(item.timestamp).toLocaleString();
          const txId = item.transactionEventId
            ? item.transactionEventId.toString()
            : "N/A";

          const row = document.createElement("tr");
          row.innerHTML = `
          <td>${timestamp}</td>
          <td>${txId}</td>
          <td>${formatValue(energy, "Wh")}</td>
          <td>${formatValue(power, "W")}</td>
          <td>${formatValue(current, "A")}</td>
          <td>${formatValue(voltage_l1, "V")}</td>
          <td>${formatValue(voltage_l2, "V")}</td>
          <td>${formatValue(voltage_l3, "V")}</td>
        `;
          tableBody.appendChild(row);
        } catch (e) {
          console.error("Error parsing meter value:", e);
          console.error("Item data:", item);
          const timestamp = new Date(item.timestamp).toLocaleString();
          const txId = item.transactionEventId
            ? item.transactionEventId.toString()
            : "N/A";

          const row = document.createElement("tr");
          row.innerHTML = `
          <td>${timestamp}</td>
          <td>${txId}</td>
          <td colspan="6" class="text-muted">Error: ${e.message}</td>
        `;
          tableBody.appendChild(row);
        }
      });

      // Update current meter values display
      document.getElementById("meter-energy").textContent = latestValues.energy;
      document.getElementById("meter-power").textContent = latestValues.power;
      document.getElementById("meter-current").textContent =
        latestValues.current;
      document.getElementById("meter-voltage-l1").textContent =
        latestValues.voltage_l1;
      document.getElementById("meter-voltage-l2").textContent =
        latestValues.voltage_l2;
      document.getElementById("meter-voltage-l3").textContent =
        latestValues.voltage_l3;
    })
    .catch((error) => {
      console.error("Error:", error);
      tableBody.innerHTML =
        '<tr><td colspan="8" class="text-center text-danger">Error loading meter values</td></tr>';
    });
}

function extractMeterValue(sampledValue, measurand, unit, phase = null) {
  if (!sampledValue || !Array.isArray(sampledValue)) {
    return null;
  }

  for (const sample of sampledValue) {
    // Check if measurand matches
    if (sample.measurand === measurand) {
      // Check if unit matches (from unitOfMeasure.unit)
      const sampleUnit = sample.unitOfMeasure && sample.unitOfMeasure.unit;
      if (sampleUnit === unit) {
        // Check phase if specified
        if (phase && sample.phase) {
          if (sample.phase === phase) return sample.value;
        } else if (!phase && !sample.phase) {
          return sample.value;
        }
      }
    }
  }

  return null;
}

// Reservation functions
function setReservationExpiry() {
  const now = new Date();
  now.setHours(now.getHours() + 1); // Add 1 hour

  const dateInput = document.getElementById("reservation-date");
  const hourInput = document.getElementById("reservation-hour");
  const minInput = document.getElementById("reservation-min");

  dateInput.value = now.toISOString().split("T")[0];
  hourInput.value = now.getHours();
  minInput.value = now.getMinutes();
}

function setReservationDatetime() {
  const dateInput = document.getElementById("reservation-date");
  const hourInput = document.getElementById("reservation-hour");
  const minInput = document.getElementById("reservation-min");
  const hiddenInput = document.getElementById("reservation-expiry-hidden");

  if (!dateInput.value) {
    alert("Please select an expiry date");
    return false;
  }

  const date = new Date(dateInput.value);
  date.setHours(parseInt(hourInput.value) || 0);
  date.setMinutes(parseInt(minInput.value) || 0);
  date.setSeconds(0);

  // Convert to ISO format with Z suffix for UTC
  const isoString = date.toISOString();
  hiddenInput.value = isoString;

  return true;
}

// Schedule functions
function refreshCompositeSchedule() {
  console.log("refreshCompositeSchedule called");
  const stationSelect = document.getElementById("composite-station-select");
  const tableBody = document.getElementById("composite-schedule-body");

  console.log("stationSelect:", stationSelect);
  console.log("tableBody:", tableBody);

  if (!stationSelect || !tableBody) {
    console.error("Required elements not found");
    return;
  }

  const selectedStation = stationSelect.value;
  console.log("selectedStation:", selectedStation);

  if (!selectedStation) {
    tableBody.innerHTML =
      '<tr><td colspan="3" class="text-center text-muted">No composite schedule data available</td></tr>';
    return;
  }

  // Show loading state
  tableBody.innerHTML =
    '<tr><td colspan="3" class="text-center text-muted">Loading composite schedule...</td></tr>';

  console.log("Fetching from:", "/api/composite-schedule/" + selectedStation);

  // Fetch composite schedule for the selected station
  fetch("/api/composite-schedule/" + selectedStation)
    .then((response) => {
      console.log("Response status:", response.status);
      return response.json();
    })
    .then((data) => {
      console.log("Received data:", data);

      if (data.error) {
        console.error("Error fetching composite schedule:", data.error);
        tableBody.innerHTML =
          '<tr><td colspan="3" class="text-center text-danger">Error loading composite schedule</td></tr>';
        return;
      }

      if (!data.schedule) {
        tableBody.innerHTML =
          '<tr><td colspan="3" class="text-center text-muted">No composite schedule found for this station</td></tr>';
        return;
      }

      // Clear and populate table
      tableBody.innerHTML = "";

      if (data.periods && data.periods.length > 0) {
        console.log("Populating table with periods:", data.periods);
        data.periods.forEach((period) => {
          const row = document.createElement("tr");
          row.innerHTML = `
            <td>${period.startPeriod}</td>
            <td>${period.limit} ${data.schedule.rateUnit}</td>
            <td>${period.numberPhases || "--"}</td>
          `;
          tableBody.appendChild(row);
        });
      } else {
        tableBody.innerHTML =
          '<tr><td colspan="3" class="text-center text-muted">No schedule periods found</td></tr>';
      }
    })
    .catch((error) => {
      console.error("Error:", error);
      tableBody.innerHTML =
        '<tr><td colspan="3" class="text-center text-danger">Error loading composite schedule</td></tr>';
    });
}

// Firmware functions
function setFirmwareRetrieveNow() {
  const now = new Date();
  document.getElementById("firmware-retrieve-date").value = now
    .toISOString()
    .split("T")[0];
  document.getElementById("firmware-retrieve-time").value = now
    .toTimeString()
    .split(" ")[0]
    .substring(0, 5); // HH:MM format only
}

function setFirmwareInstallNow() {
  const now = new Date();
  document.getElementById("firmware-install-date").value = now
    .toISOString()
    .split("T")[0];
  document.getElementById("firmware-install-time").value = now
    .toTimeString()
    .split(" ")[0]
    .substring(0, 5); // HH:MM format only
}

function updateFirmwareRetrieveDatetime() {
  const date = document.getElementById("firmware-retrieve-date").value;
  const time = document.getElementById("firmware-retrieve-time").value;
  console.log("updateFirmwareRetrieveDatetime called with:", { date, time });

  if (date && time) {
    try {
      // Ensure time is in HH:MM format for browser compatibility
      const timeFormatted = time.substring(0, 5);
      const datetimeString = date + "T" + timeFormatted;
      console.log("Creating date from string:", datetimeString);
      const datetime = new Date(datetimeString);
      console.log("Created datetime object:", datetime);

      if (isNaN(datetime.getTime())) {
        console.error("Invalid date/time combination:", date, time);
        return;
      }

      const isoString = datetime.toISOString();
      console.log("ISO string:", isoString);
      document.getElementById("firmware-retrieve-datetime").value = isoString;
      console.log("Updated hidden field successfully");
    } catch (error) {
      console.error("Error creating date:", error);
    }
  } else {
    console.log("Missing date or time:", { date, time });
  }
}

function updateFirmwareInstallDatetime() {
  const date = document.getElementById("firmware-install-date").value;
  const time = document.getElementById("firmware-install-time").value;
  if (date && time) {
    try {
      // Ensure time is in HH:MM format for browser compatibility
      const timeFormatted = time.substring(0, 5);
      const datetime = new Date(date + "T" + timeFormatted);
      if (isNaN(datetime.getTime())) {
        console.error("Invalid date/time combination:", date, time);
        return;
      }
      document.getElementById("firmware-install-datetime").value =
        datetime.toISOString();
    } catch (error) {
      console.error("Error creating date:", error);
    }
  }
}

// Utility function to convert UTC datetime to local time
function formatLocalTime(utcDateTimeString) {
  if (!utcDateTimeString || utcDateTimeString === "N/A") {
    return "N/A";
  }
  try {
    const date = new Date(utcDateTimeString);
    if (isNaN(date.getTime())) {
      return "Invalid Date";
    }
    return date.toLocaleString();
  } catch (error) {
    console.error("Error formatting date:", error);
    return "Error";
  }
}

// Function to convert all UTC times on the page to local time
function convertUTCToLocalTime() {
  const utcTimeElements = document.querySelectorAll(".utc-time");

  utcTimeElements.forEach(function (element) {
    const utcString = element.getAttribute("data-utc");
    if (utcString) {
      const localTime = formatLocalTime(utcString);
      element.textContent = localTime;
    }
  });
}

// Function to refresh local times after dynamic content updates
function refreshLocalTimes() {
  convertUTCToLocalTime();
}

// Initialize dashboard when DOM is loaded
console.log("=== DASHBOARD.JS LOADED ===");
document.addEventListener("DOMContentLoaded", function () {
  console.log("=== DOM CONTENT LOADED ===");
  // Add event listener to station dropdown
  const stationSelect = document.querySelector('select[name="chargeBoxId"]');
  if (stationSelect) {
    stationSelect.addEventListener("change", updateTransactionDropdown);
  }

  // Add event listener for meter station change
  const meterStationSelect = document.getElementById("meter-station-select");
  if (meterStationSelect) {
    meterStationSelect.addEventListener("change", refreshMeterValues);
  }

  // Add event listener for composite schedule station change
  const compositeStationSelect = document.getElementById(
    "composite-station-select"
  );
  if (compositeStationSelect) {
    compositeStationSelect.addEventListener("change", refreshCompositeSchedule);
  }

  // Convert all UTC times to local time
  convertUTCToLocalTime();

  // Add event listener for profile station change
  const profileStationSelect = document.getElementById(
    "profile-station-select"
  );
  if (profileStationSelect) {
    profileStationSelect.addEventListener("change", function () {
      const selectedStation = this.value;
      const transactionSelect = document.getElementById(
        "profile-transaction-select"
      );

      if (!selectedStation) {
        transactionSelect.innerHTML =
          '<option value="">Select Active Transaction</option>';
        return;
      }

      fetch("/api/transactions/" + selectedStation)
        .then((response) => response.json())
        .then((data) => {
          transactionSelect.innerHTML =
            '<option value="">Select Active Transaction</option>';
          if (data.length > 0) {
            data.forEach((tx) => {
              const option = document.createElement("option");
              option.value = tx.transactionId;
              option.textContent =
                tx.transactionId.substring(0, 8) + "... (" + tx.stationId + ")";
              transactionSelect.appendChild(option);
            });
          }
        })
        .catch((error) => {
          console.error("Error:", error);
          transactionSelect.innerHTML =
            '<option value="">Error loading transactions</option>';
        });
    });
  }

  // Add event listeners for firmware datetime updates
  const retrieveDate = document.getElementById("firmware-retrieve-date");
  const retrieveTime = document.getElementById("firmware-retrieve-time");
  const installDate = document.getElementById("firmware-install-date");
  const installTime = document.getElementById("firmware-install-time");

  console.log("Firmware elements found:", {
    retrieveDate,
    retrieveTime,
    installDate,
    installTime,
  });

  // Force browser to show we're here
  if (retrieveDate || retrieveTime || installDate || installTime) {
    console.log("FIRMWARE ELEMENTS DETECTED!");
  } else {
    console.log("NO FIRMWARE ELEMENTS FOUND!");
    alert("No firmware elements found - check if you're on the Firmware tab");
  }

  if (retrieveDate && retrieveTime) {
    retrieveDate.addEventListener("change", updateFirmwareRetrieveDatetime);
    retrieveTime.addEventListener("change", updateFirmwareRetrieveDatetime);

    // Always set default values on page load
    const now = new Date();
    const dateStr = now.toISOString().split("T")[0];
    const timeStr = now.toTimeString().split(" ")[0];

    // Set values directly (format time without seconds to avoid browser validation)
    retrieveDate.value = dateStr;
    retrieveTime.value = timeStr.substring(0, 5); // HH:MM format

    console.log("Current time string:", now.toTimeString());
    console.log("Time value being set:", timeStr);
    console.log("Set retrieve defaults:", {
      date: dateStr,
      time: timeStr,
    });

    // Force DOM update and then call the function
    retrieveDate.dispatchEvent(new Event("change"));
    retrieveTime.dispatchEvent(new Event("change"));

    // Also call the function directly
    updateFirmwareRetrieveDatetime();
  }
  if (installDate && installTime) {
    installDate.addEventListener("change", updateFirmwareInstallDatetime);
    installTime.addEventListener("change", updateFirmwareInstallDatetime);

    // Always set default values on page load
    const now = new Date();
    const dateStr = now.toISOString().split("T")[0];
    const timeStr = now.toTimeString().split(" ")[0];

    // Set values directly (format time without seconds to avoid browser validation)
    installDate.value = dateStr;
    installTime.value = timeStr.substring(0, 5); // HH:MM format

    console.log("Current time string:", now.toTimeString());
    console.log("Time value being set:", timeStr);
    console.log("Set install defaults:", {
      date: dateStr,
      time: timeStr,
    });

    // Force DOM update and then call the function
    installDate.dispatchEvent(new Event("change"));
    installTime.dispatchEvent(new Event("change"));

    // Also call the function directly
    updateFirmwareInstallDatetime();
  }

  // Firmware form submission
  const firmwareForm = document.querySelector(
    'form[action="/op/update-firmware"]'
  );
  console.log("Firmware form found:", firmwareForm);

  if (firmwareForm) {
    firmwareForm.addEventListener("submit", function (e) {
      console.log("Firmware form submission started");
      console.log("Form action:", firmwareForm.action);
      console.log("Form method:", firmwareForm.method);

      const retrieveDate = document.getElementById(
        "firmware-retrieve-date"
      ).value;
      const retrieveTime = document.getElementById(
        "firmware-retrieve-time"
      ).value;
      const installDate = document.getElementById(
        "firmware-install-date"
      ).value;
      const installTime = document.getElementById(
        "firmware-install-time"
      ).value;

      console.log("Form values:", {
        retrieveDate,
        retrieveTime,
        installDate,
        installTime,
      });

      // Validate that both date and time are provided
      if (!retrieveDate || !retrieveTime) {
        e.preventDefault();
        console.log("Validation failed: missing retrieve date/time");
        alert("Please select both Retrieve Date and Time");
        return;
      }

      if (!installDate || !installTime) {
        e.preventDefault();
        console.log("Validation failed: missing install date/time");
        alert("Please select both Install Date and Time");
        return;
      }

      // Update hidden datetime fields
      if (retrieveDate && retrieveTime) {
        try {
          const retrieveDateTime = new Date(retrieveDate + "T" + retrieveTime);
          if (isNaN(retrieveDateTime.getTime())) {
            e.preventDefault();
            alert("Invalid Retrieve Date/Time combination");
            return;
          }
          document.getElementById("firmware-retrieve-datetime").value =
            retrieveDateTime.toISOString();
          console.log("Set retrieve datetime:", retrieveDateTime.toISOString());
        } catch (error) {
          e.preventDefault();
          alert("Error processing Retrieve Date/Time");
          return;
        }
      }

      if (installDate && installTime) {
        try {
          const installDateTime = new Date(installDate + "T" + installTime);
          if (isNaN(installDateTime.getTime())) {
            e.preventDefault();
            alert("Invalid Install Date/Time combination");
            return;
          }
          document.getElementById("firmware-install-datetime").value =
            installDateTime.toISOString();
          console.log("Set install datetime:", installDateTime.toISOString());
        } catch (error) {
          e.preventDefault();
          alert("Error processing Install Date/Time");
          return;
        }
      }

      console.log("Form validation passed, submitting...");
      console.log("Form data being submitted:");
      console.log("- Station ID:", document.getElementById("stationId").value);
      console.log(
        "- Firmware URL:",
        document.getElementById("firmwareUrl").value
      );
      console.log(
        "- Retrieve DateTime:",
        document.getElementById("firmware-retrieve-datetime").value
      );
      console.log(
        "- Install DateTime:",
        document.getElementById("firmware-install-datetime").value
      );
    });
  }
});
