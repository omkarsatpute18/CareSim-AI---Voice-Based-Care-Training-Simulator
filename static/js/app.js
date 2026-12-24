"use strict";

/**
 * CareSim AI frontend controller.
 * Handles API requests, session state, conversation rendering,
 * voice interaction and educational feedback.
 */

document.addEventListener("DOMContentLoaded", () => {

    const voice = window.careVoice;

    const elements = {
        start: document.getElementById("start-button"),
        mic: document.getElementById("mic-button"),
        send: document.getElementById("send-button"),
        reset: document.getElementById("reset-button"),
        stop: document.getElementById("stop-button"),
        end: document.getElementById("end-button"),

        form: document.getElementById("message-form"),
        input: document.getElementById("message-input"),

        log: document.getElementById("conversation-log"),
        welcome: document.getElementById("welcome-screen"),

        status: document.getElementById("session-status"),
        statusText: document.getElementById("status-text"),

        notice: document.getElementById("notice"),

        voiceTitle: document.getElementById("voice-title"),
        voiceStatus: document.getElementById("voice-status"),
        voiceOutput: document.getElementById("voice-output"),

        turns: document.getElementById("turn-counter"),

        feedbackSection:
            document.getElementById("feedback-section"),

        feedbackCategories:
            document.getElementById("feedback-categories"),

        feedbackStrengths:
            document.getElementById("feedback-strengths"),

        feedbackImprovements:
            document.getElementById("feedback-improvements"),

        feedbackSummary:
            document.getElementById("feedback-summary"),

        feedbackDisclaimer:
            document.getElementById("feedback-disclaimer")
    };

    const state = {
        sessionId: null,
        status: "idle",
        turnCount: 0,
        maxTurns: 30,
        busy: false,
        listening: false,
        speaking: false,
        feedbackReady: false,
        stopRequested: false,
        operationId: 0
    };

    // --------------------------------------------------
    // API client
    // --------------------------------------------------

    async function apiRequest(path, method = "GET", body = null) {

        const options = {
            method,
            cache: "no-store",
            headers: {
                "Accept": "application/json"
            }
        };

        if (body !== null) {

            options.headers["Content-Type"] =
                "application/json";

            options.body = JSON.stringify(body);
        }

        let response;

        try {

            response = await fetch(path, options);

        } catch (error) {

            throw new Error(
                "Unable to connect to CareSim AI. " +
                "Check whether the backend server is running."
            );
        }

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {

            const error = new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "The request could not be completed."
            );

            error.status = response.status;

            throw error;
        }

        return data;
    }

    function sessionPath(action = "") {

        const id = encodeURIComponent(state.sessionId);

        return `/api/session/${id}${action}`;
    }

    // --------------------------------------------------
    // Interface helpers
    // --------------------------------------------------

    function showNotice(message, error = false) {

        elements.notice.textContent = message;
        elements.notice.hidden = false;

        elements.notice.classList.toggle("error", error);
    }

    function clearNotice() {

        elements.notice.hidden = true;
        elements.notice.textContent = "";
    }

    function setVoiceStatus(message) {

        elements.voiceStatus.textContent = message;
    }

    function setStatus(status) {

        state.status = status;

        const labels = {
            idle: "Not started",
            active: "Active",
            paused: "Paused",
            completed: "Completed"
        };

        elements.status.dataset.state = status;

        elements.statusText.textContent =
            labels[status] || status;

        updateControls();
    }

    function updateControls() {

        const active = state.status === "active";

        const canInteract =
            active &&
            !state.busy &&
            !state.stopRequested &&
            state.turnCount < state.maxTurns;

        elements.start.disabled =
            state.busy || state.status !== "idle";

        elements.input.disabled =
            !canInteract || state.listening;

        elements.send.disabled =
            !canInteract || state.listening;

        elements.mic.disabled =
            !canInteract ||
            !voice.recognitionSupported;

        elements.reset.disabled =
            !state.sessionId || state.busy;

        elements.stop.disabled =
            !active || state.stopRequested;

        const canRetryFeedback =
            state.status === "completed" &&
            !state.feedbackReady;

        elements.end.disabled =
            state.busy ||
            state.stopRequested ||
            (!active && !canRetryFeedback);

        elements.end.textContent = canRetryFeedback
            ? "Retry feedback"
            : "End & review";

        elements.mic.setAttribute(
            "aria-pressed",
            String(state.listening)
        );

        elements.mic.setAttribute(
            "aria-label",
            state.listening
                ? "Stop voice input"
                : "Start voice input"
        );

        elements.voiceTitle.textContent =
            state.listening
                ? "Listening..."
                : "Speak to Margaret";

        elements.turns.textContent =
            `Turn ${state.turnCount} of ${state.maxTurns}`;
    }

    function setBusy(busy) {

        state.busy = busy;

        updateControls();
    }

    function stopAudio() {

        voice.stopAll();

        state.listening = false;
        state.speaking = false;

        updateControls();
    }

    function applySessionData(data) {

        state.sessionId =
            data.session_id || state.sessionId;

        state.turnCount =
            data.turn_count ?? state.turnCount;

        state.maxTurns =
            data.max_turns ?? state.maxTurns;

        if (data.status) {
            setStatus(data.status);
        }

        updateControls();
    }

    function appendMessage(speaker, content) {

        const labels = {
            student: "You",
            margaret: "Margaret",
            system: "Training support"
        };

        const role = Object.hasOwn(labels, speaker)
            ? speaker
            : "system";

        const message = document.createElement("div");

        message.className = `message ${role}`;

        const label = document.createElement("div");

        label.className = "message-label";
        label.textContent = labels[role];

        const body = document.createElement("div");

        body.className = "message-body";

        // Render model and user content as plain text.
        body.textContent = content;

        message.append(label, body);

        elements.log.appendChild(message);

        elements.log.scrollTop =
            elements.log.scrollHeight;

        return message;
    }

    function clearConversation() {

        elements.log.replaceChildren();

        elements.input.value = "";

        elements.feedbackSection.hidden = true;

        elements.feedbackCategories.replaceChildren();
        elements.feedbackStrengths.replaceChildren();
        elements.feedbackImprovements.replaceChildren();

        elements.feedbackSummary.textContent = "";
        elements.feedbackDisclaimer.textContent = "";

        state.feedbackReady = false;
    }

    function speakReply(text, speaker = "margaret") {

        if (!elements.voiceOutput.checked) {

            setVoiceStatus("Voice playback is turned off.");

            return;
        }

        if (!voice.synthesisSupported) {

            setVoiceStatus(
                "Voice playback is unavailable. Read the transcript."
            );

            return;
        }

        if (state.stopRequested) {
            return;
        }

        const operation = state.operationId;

        voice.speak(text, {

            system: speaker === "system",

            onStart: () => {

                if (operation !== state.operationId) {
                    return;
                }

                state.speaking = true;

                setVoiceStatus(
                    speaker === "system"
                        ? "Training support is speaking..."
                        : "Margaret is speaking..."
                );
            },

            onEnd: () => {

                if (operation !== state.operationId) {
                    return;
                }

                state.speaking = false;

                setVoiceStatus(
                    state.status === "active"
                        ? "Microphone ready."
                        : "Voice input is unavailable."
                );

                updateControls();
            },

            onError: message => {

                if (operation === state.operationId) {
                    setVoiceStatus(message);
                }
            }
        });
    }

    // --------------------------------------------------
    // Start a training session
    // --------------------------------------------------

    async function startSession() {

        if (state.busy || state.sessionId) {
            return;
        }

        const operation = ++state.operationId;

        clearNotice();
        setBusy(true);

        try {

            const data = await apiRequest(
                "/api/session/start",
                "POST"
            );

            if (operation !== state.operationId) {
                return;
            }

            clearConversation();

            state.stopRequested = false;

            applySessionData(data);

            appendMessage(
                "margaret",
                data.greeting
            );

            setVoiceStatus(
                voice.recognitionSupported
                    ? "Microphone ready."
                    : "Voice input unavailable. Please type."
            );

            speakReply(data.greeting);

        } catch (error) {

            showNotice(error.message, true);

        } finally {

            if (operation === state.operationId) {
                setBusy(false);
            }
        }
    }

    // --------------------------------------------------
    // Send student messages
    // --------------------------------------------------

    async function sendMessage(message) {

        const text = message.trim();

        if (
            !text ||
            !state.sessionId ||
            state.status !== "active" ||
            state.busy ||
            state.stopRequested ||
            state.turnCount >= state.maxTurns
        ) {
            return;
        }

        if (text.length > 2000) {

            showNotice(
                "Please keep your message within 2000 characters.",
                true
            );

            return;
        }

        const operation = ++state.operationId;

        stopAudio();
        clearNotice();
        setBusy(true);

        elements.input.value = "";

        const studentMessage = appendMessage(
            "student",
            text
        );

        setVoiceStatus("Waiting for a reply...");

        try {

            const data = await apiRequest(
                "/api/chat",
                "POST",
                {
                    session_id: state.sessionId,
                    message: text
                }
            );

            if (
                operation !== state.operationId ||
                state.stopRequested
            ) {
                return;
            }

            setStatus(data.status);

            appendMessage(
                data.speaker,
                data.reply
            );

            if (data.safety_triggered) {

                stopAudio();

                showNotice(
                    "Training paused. Please speak with your trainer.",
                    true
                );

                setVoiceStatus("Training paused.");

                speakReply(data.reply, "system");

                return;
            }

            state.turnCount += 1;

            updateControls();

            if (state.turnCount >= state.maxTurns) {

                showNotice(
                    "The session turn limit has been reached. " +
                    "End the session to review your feedback."
                );
            }

            setVoiceStatus("Microphone ready.");

            speakReply(
                data.reply,
                data.speaker
            );

        } catch (error) {

            if (operation !== state.operationId) {
                return;
            }

            studentMessage.classList.add("failed");

            showNotice(error.message, true);

            if (error.status === 404) {

                returnToWelcome();

            } else {

                // Reconcile the session before allowing a retry.
                try {

                    const session = await apiRequest(
                        sessionPath()
                    );

                    if (operation !== state.operationId) {
                        return;
                    }

                    applySessionData(session);

                    showNotice(
                        error.message +
                        " The session status has been refreshed.",
                        true
                    );

                } catch (statusError) {

                    if (operation !== state.operationId) {
                        return;
                    }

                    state.stopRequested = true;

                    showNotice(
                        "The session state could not be verified. " +
                        "Reset the session before continuing.",
                        true
                    );
                }
            }

            setVoiceStatus("Reply unavailable.");

        } finally {

            if (operation === state.operationId) {
                setBusy(false);
            }
        }
    }

    // --------------------------------------------------
    // Voice input
    // --------------------------------------------------

    function toggleMicrophone() {

        if (
            state.status !== "active" ||
            state.busy ||
            state.stopRequested
        ) {
            return;
        }

        if (state.listening) {

            voice.stopListening();

            return;
        }

        stopAudio();
        clearNotice();

        const operation = state.operationId;

        state.listening = true;

        updateControls();

        setVoiceStatus("Starting microphone...");

        voice.startListening({

            onStart: () => {

                if (operation !== state.operationId) {
                    return;
                }

                state.listening = true;

                setVoiceStatus(
                    "Listening. Speak naturally."
                );

                updateControls();
            },

            onResult: transcript => {

                if (
                    operation !== state.operationId ||
                    state.stopRequested
                ) {
                    return;
                }

                state.listening = false;

                // Send the recognised speech automatically.
                sendMessage(transcript);
            },

            onEnd: () => {

                if (operation !== state.operationId) {
                    return;
                }

                state.listening = false;

                if (!state.busy) {
                    setVoiceStatus("Microphone ready.");
                }

                updateControls();
            },

            onError: message => {

                if (operation !== state.operationId) {
                    return;
                }

                state.listening = false;

                showNotice(message, true);
                setVoiceStatus(message);

                updateControls();
            }
        });
    }

    // --------------------------------------------------
    // Stop training
    // --------------------------------------------------

    async function stopSession() {

        if (
            !state.sessionId ||
            state.status !== "active" ||
            state.stopRequested
        ) {
            return;
        }

        const operation = ++state.operationId;

        state.stopRequested = true;

        stopAudio();
        setBusy(true);

        showNotice(
            "Stopping training. Please wait for confirmation."
        );

        setVoiceStatus("Training stopped locally.");

        try {

            const data = await apiRequest(
                sessionPath("/stop"),
                "POST"
            );

            if (operation !== state.operationId) {
                return;
            }

            applySessionData(data);

            appendMessage(
                "system",
                data.message
            );

            showNotice(
                "Training paused. Please speak with your trainer.",
                true
            );

            setVoiceStatus("Training paused.");

        } catch (error) {

            showNotice(
                "Training has stopped on this device, but " +
                "the server pause could not be confirmed. " +
                "Please inform your trainer.",
                true
            );

            // Do not resume interaction after a failed stop.
            state.stopRequested = true;

        } finally {

            if (operation === state.operationId) {
                setBusy(false);
            }
        }
    }

    // --------------------------------------------------
    // Educational feedback
    // --------------------------------------------------

    function renderList(container, items) {

        container.replaceChildren();

        if (!Array.isArray(items) || items.length === 0) {

            const item = document.createElement("li");

            item.textContent =
                "No specific observations were provided.";

            container.appendChild(item);

            return;
        }

        for (const text of items) {

            const item = document.createElement("li");

            item.textContent = text;

            container.appendChild(item);
        }
    }

    function renderFeedback(feedback) {

        elements.feedbackCategories.replaceChildren();

        const categories = [
            ["communication", "Communication"],
            ["consent", "Consent"],
            ["dignity", "Dignity"]
        ];

        for (const [key, title] of categories) {

            const result = feedback[key];

            if (!result) {
                continue;
            }

            const category = document.createElement("article");

            category.className = "feedback-category";

            const heading = document.createElement("h3");

            heading.textContent = title;

            const score = document.createElement("div");

            score.className = "feedback-score";

            score.textContent = `${result.score} / 5`;

            const description = document.createElement("p");

            description.textContent = result.feedback;

            category.append(
                heading,
                score,
                description
            );

            elements.feedbackCategories.appendChild(
                category
            );
        }

        renderList(
            elements.feedbackStrengths,
            feedback.strengths
        );

        renderList(
            elements.feedbackImprovements,
            feedback.improvements
        );

        elements.feedbackSummary.textContent =
            feedback.summary || "";

        elements.feedbackDisclaimer.textContent =
            feedback.disclaimer ||
            "AI-generated formative feedback. " +
            "Not a clinical competency assessment.";

        elements.feedbackSection.hidden = false;

        state.feedbackReady = true;

        elements.feedbackSection.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    async function endSession() {

        if (
            !state.sessionId ||
            state.busy ||
            state.stopRequested ||
            state.status === "paused" ||
            state.feedbackReady
        ) {
            return;
        }

        const operation = ++state.operationId;

        stopAudio();
        clearNotice();
        setBusy(true);

        showNotice(
            "Preparing your educational feedback..."
        );

        setVoiceStatus("Ending the training session.");

        try {

            const data = await apiRequest(
                sessionPath("/end"),
                "POST"
            );

            if (operation !== state.operationId) {
                return;
            }

            applySessionData(data);

            if (data.feedback) {

                renderFeedback(data.feedback);

                showNotice(
                    "Session completed. Your feedback is ready."
                );

            } else {

                state.feedbackReady = true;

                showNotice(
                    data.message ||
                    "Session completed."
                );
            }

            setVoiceStatus("Session completed.");

        } catch (error) {

            if (operation !== state.operationId) {
                return;
            }

            showNotice(error.message, true);

            // Feedback failure may occur after session completion.
            try {

                const session = await apiRequest(
                    sessionPath()
                );

                if (operation !== state.operationId) {
                    return;
                }

                applySessionData(session);

            } catch (statusError) {

                if (operation !== state.operationId) {
                    return;
                }

                state.stopRequested = true;

                showNotice(
                    "Unable to verify the session status. " +
                    "Reset before starting another interaction.",
                    true
                );
            }

        } finally {

            if (operation === state.operationId) {
                setBusy(false);
            }
        }
    }

    // --------------------------------------------------
    // Reset session
    // --------------------------------------------------

    function returnToWelcome() {

        stopAudio();

        clearConversation();

        state.sessionId = null;
        state.turnCount = 0;
        state.stopRequested = false;
        state.feedbackReady = false;

        elements.log.appendChild(elements.welcome);

        setStatus("idle");

        setVoiceStatus(
            "Start a session to use voice input."
        );
    }

    async function resetSession() {

        if (!state.sessionId || state.busy) {
            return;
        }

        if (
            state.status === "paused" ||
            state.stopRequested
        ) {

            const confirmed = window.confirm(
                "This training session was stopped. " +
                "Only begin another session after speaking " +
                "with your trainer and when you are ready. " +
                "Start a new session?"
            );

            if (!confirmed) {
                return;
            }

        } else {

            const confirmed = window.confirm(
                "Reset this session? The current conversation " +
                "and feedback will be removed."
            );

            if (!confirmed) {
                return;
            }
        }

        const operation = ++state.operationId;

        stopAudio();
        clearNotice();
        setBusy(true);

        try {

            const data = await apiRequest(
                sessionPath("/reset"),
                "POST"
            );

            if (operation !== state.operationId) {
                return;
            }

            clearConversation();

            state.stopRequested = false;

            applySessionData(data);

            appendMessage(
                "margaret",
                data.greeting
            );

            setVoiceStatus("New session started.");

            speakReply(data.greeting);

        } catch (error) {

            if (error.status === 404) {

                returnToWelcome();

                showNotice(
                    "The previous session expired. " +
                    "You can start a new conversation."
                );

            } else {

                showNotice(error.message, true);
            }

        } finally {

            if (operation === state.operationId) {
                setBusy(false);
            }
        }
    }

    // --------------------------------------------------
    // Event listeners
    // --------------------------------------------------

    elements.start.addEventListener(
        "click",
        startSession
    );

    elements.mic.addEventListener(
        "click",
        toggleMicrophone
    );

    elements.stop.addEventListener(
        "click",
        stopSession
    );

    elements.end.addEventListener(
        "click",
        endSession
    );

    elements.reset.addEventListener(
        "click",
        resetSession
    );

    elements.form.addEventListener(
        "submit",
        event => {

            event.preventDefault();

            sendMessage(elements.input.value);
        }
    );

    elements.input.addEventListener(
        "keydown",
        event => {

            if (
                event.key === "Enter" &&
                !event.shiftKey &&
                !event.isComposing
            ) {

                event.preventDefault();

                sendMessage(elements.input.value);
            }
        }
    );

    elements.voiceOutput.addEventListener(
        "change",
        () => {

            if (!elements.voiceOutput.checked) {

                voice.stopSpeaking();

                state.speaking = false;

                setVoiceStatus(
                    "Voice playback is turned off."
                );

            } else {

                setVoiceStatus(
                    state.status === "active"
                        ? "Voice playback enabled."
                        : "Voice playback enabled for the next session."
                );
            }
        }
    );

    window.addEventListener(
        "pagehide",
        () => voice.stopAll()
    );

    if (!voice.recognitionSupported) {

        setVoiceStatus(
            "Voice input is unavailable in this browser. " +
            "Text input is supported."
        );
    }

    updateControls();
});