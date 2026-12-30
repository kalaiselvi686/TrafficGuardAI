// TrafficGuard AI Browser Voice Assistant (Web Speech API)
(function () {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const synth = window.speechSynthesis;

  const fab = document.getElementById("voice-fab");
  const statusEl = document.getElementById("voice-status-text");
  const transcriptEl = document.getElementById("voice-transcript");
  const supportEl = document.getElementById("voice-support-banner");

  function speak(text) {
    if (!synth) return;
    try {
      synth.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.rate = 1.0;
      utter.pitch = 1.0;
      utter.lang = "en-US";
      synth.speak(utter);
    } catch (_) {
      // Silently ignore speech synthesis blocks
    }
  }

  function handleCommand(rawText) {
    const cmd = rawText.toLowerCase().trim();
    if (transcriptEl) transcriptEl.textContent = `"${rawText}"`;

    const routes = [
      { keys: ["dashboard", "home", "overview"], url: "/", msg: "Opening Smart Traffic Dashboard." },
      { keys: ["predict", "forecast", "congestion"], url: "/traffic/prediction/", msg: "Opening AI Traffic Prediction." },
      { keys: ["vehicle", "detect", "camera", "car count"], url: "/traffic/vehicles/", msg: "Opening Vehicle Detection." },
      { keys: ["damage", "pothole", "crack"], url: "/traffic/damage/", msg: "Opening Road Damage Detection." },
      { keys: ["parking", "slot", "reserve"], url: "/parking/", msg: "Opening Smart Parking." },
      { keys: ["emergency", "ambulance", "hospital", "help me"], url: "/emergency/", msg: "Opening Emergency Assistance. For urgent life-threatening emergencies, dial 1 1 2 or 1 0 8." },
      { keys: ["nearby", "fuel", "petrol", "ev", "charging", "services"], url: "/services/", msg: "Opening Nearby Service Discovery." },
      { keys: ["signal", "light", "green time"], url: "/traffic/signals/", msg: "Opening Smart Traffic Signals." },
      { keys: ["safety", "offline", "first aid", "cpr"], url: "/offline-safety/", msg: "Opening Offline Safety Guide. Emergency numbers are 1 1 2 for national emergency and 1 0 8 for ambulance." },
    ];

    for (const r of routes) {
      if (r.keys.some((k) => cmd.includes(k))) {
        speak(r.msg);
        if (statusEl) statusEl.textContent = r.msg;
        setTimeout(() => { window.location.href = r.url; }, 650);
        return;
      }
    }

    if (cmd.includes("read") || cmd.includes("tip") || cmd.includes("advice")) {
      const tip = "Key road safety tips: pull over with hazard lights during a breakdown, dial 1 1 2 or 1 0 8 for emergencies, keep double following distance in rain or fog, and never move severely injured victims unless there is imminent danger.";
      speak(tip);
      if (statusEl) statusEl.textContent = tip;
      return;
    }

    const fallback = "Sorry, I didn't recognize that command. Try saying: open parking, emergency help, predict traffic, smart signals, or read safety tips.";
    speak(fallback);
    if (statusEl) statusEl.textContent = fallback;
  }

  // Expose helper for quick-action buttons
  window.TrafficGuardVoice = {
    speak,
    runCommand: handleCommand,
    supported: Boolean(SpeechRecognition),
  };

  if (supportEl) {
    if (SpeechRecognition) {
      supportEl.className = "alert alert-info py-2 px-3 small mb-3";
      supportEl.textContent = "Web Speech Recognition & Synthesis detected. Click the microphone button to issue voice commands.";
    } else {
      supportEl.className = "alert alert-warning py-2 px-3 small mb-3";
      supportEl.textContent = "Speech recognition is not supported in this browser (best supported in Chrome/Edge). You can still use the quick command buttons and audio read-aloud below.";
    }
  }

  let recognition = null;
  let isListening = false;

  if (SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
      isListening = true;
      if (fab) fab.classList.add("listening");
      if (statusEl) statusEl.textContent = "Listening... say a command like 'open parking' or 'emergency help'.";
    };

    recognition.onresult = (event) => {
      const text = event.results[0][0].transcript;
      handleCommand(text);
    };

    recognition.onerror = (event) => {
      if (statusEl) statusEl.textContent = `Voice error: ${event.error}. Check microphone permissions.`;
    };

    recognition.onend = () => {
      isListening = false;
      if (fab) fab.classList.remove("listening");
    };
  }

  function toggleListening() {
    if (!recognition) {
      window.location.href = "/offline-safety/";
      return;
    }
    if (isListening) {
      recognition.stop();
    } else {
      try { recognition.start(); } catch (_) { /* already active */ }
    }
  }

  if (fab) fab.addEventListener("click", toggleListening);

  const pageMicBtn = document.getElementById("page-voice-btn");
  if (pageMicBtn) pageMicBtn.addEventListener("click", toggleListening);
})();
