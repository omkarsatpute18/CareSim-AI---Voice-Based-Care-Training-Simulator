"use strict";

/**
 * Browser-based speech recognition and speech synthesis.
 * No additional speech API credentials are required.
 */

class VoiceController {

    constructor() {
        this.Recognition =
            window.SpeechRecognition ||
            window.webkitSpeechRecognition;

        this.synthesis = window.speechSynthesis;

        this.recognition = null;
        this.listening = false;
        this.speaking = false;
        this.voices = [];

        this.recognitionSupported = Boolean(this.Recognition);

        this.synthesisSupported = Boolean(
            this.synthesis &&
            window.SpeechSynthesisUtterance
        );

        this.loadVoices();

        if (this.synthesisSupported) {
            this.synthesis.addEventListener(
                "voiceschanged",
                () => this.loadVoices()
            );
        }
    }

    loadVoices() {
        if (this.synthesisSupported) {
            this.voices = this.synthesis.getVoices();
        }
    }

    getPreferredVoice() {

        const preferredNames = [
            "Microsoft Hazel",
            "Microsoft Sonia",
            "Google UK English Female",
            "Microsoft Susan",
            "Samantha"
        ];

        for (const name of preferredNames) {

            const voice = this.voices.find(
                item => item.name.includes(name)
            );

            if (voice) {
                return voice;
            }
        }

        return (
            this.voices.find(
                voice => voice.lang === "en-GB"
            ) ||
            this.voices.find(
                voice => voice.lang.startsWith("en")
            ) ||
            null
        );
    }

    startListening({
        onResult,
        onStart,
        onEnd,
        onError
    } = {}) {

        if (!this.recognitionSupported) {

            onError?.(
                "Voice input is not supported by this browser. " +
                "Please type your message instead."
            );

            return;
        }

        if (this.recognition) {
            return;
        }

        this.stopSpeaking();

        const recognition = new this.Recognition();

        recognition.lang = "en-GB";
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;

        this.recognition = recognition;

        recognition.onstart = () => {

            if (this.recognition !== recognition) {
                return;
            }

            this.listening = true;
            onStart?.();
        };

        recognition.onresult = event => {

            if (this.recognition !== recognition) {
                return;
            }

            const transcript =
                event.results[0][0].transcript.trim();

            if (transcript) {
                onResult?.(transcript);
            }
        };

        recognition.onerror = event => {

            if (this.recognition !== recognition) {
                return;
            }

            const errors = {
                "not-allowed":
                    "Microphone permission was denied. " +
                    "Allow microphone access or type your message.",

                "audio-capture":
                    "No microphone was detected.",

                "no-speech":
                    "No speech was detected. Please try again.",

                "network":
                    "The speech recognition service is unavailable.",

                "service-not-allowed":
                    "Speech recognition is unavailable in this browser."
            };

            if (event.error !== "aborted") {

                onError?.(
                    errors[event.error] ||
                    "Voice input failed. Please try again."
                );
            }
        };

        recognition.onend = () => {

            if (this.recognition !== recognition) {
                return;
            }

            this.recognition = null;
            this.listening = false;

            onEnd?.();
        };

        try {

            recognition.start();

        } catch (error) {

            this.recognition = null;
            this.listening = false;

            onError?.(
                "Unable to start the microphone."
            );

            onEnd?.();
        }
    }

    stopListening() {

        if (this.recognition) {

            try {
                this.recognition.stop();
            } catch (error) {
                this.cancelListening();
            }
        }
    }

    cancelListening() {

        const recognition = this.recognition;

        this.recognition = null;
        this.listening = false;

        if (recognition) {

            try {
                recognition.abort();
            } catch (error) {
                // Recognition may already have stopped.
            }
        }
    }

    speak(text, {
        system = false,
        onStart,
        onEnd,
        onError
    } = {}) {

        if (!this.synthesisSupported || !text) {
            onEnd?.();
            return;
        }

        this.cancelListening();
        this.stopSpeaking();

        const utterance =
            new SpeechSynthesisUtterance(text);

        utterance.lang = "en-GB";
        utterance.volume = 1;

        // Slightly slower speech for the resident character.
        utterance.rate = system ? 1.0 : 0.88;
        utterance.pitch = system ? 1.0 : 0.95;

        if (!system) {

            const preferredVoice =
                this.getPreferredVoice();

            if (preferredVoice) {
                utterance.voice = preferredVoice;
            }
        }

        this.currentUtterance = utterance;

        utterance.onstart = () => {

            if (this.currentUtterance !== utterance) {
                return;
            }

            this.speaking = true;
            onStart?.();
        };

        utterance.onend = () => {

            if (this.currentUtterance !== utterance) {
                return;
            }

            this.currentUtterance = null;
            this.speaking = false;

            onEnd?.();
        };

        utterance.onerror = event => {

            if (this.currentUtterance !== utterance) {
                return;
            }

            this.currentUtterance = null;
            this.speaking = false;

            if (
                event.error !== "canceled" &&
                event.error !== "interrupted"
            ) {
                onError?.(
                    "Audio playback is unavailable."
                );
            }

            onEnd?.();
        };

        try {

            this.synthesis.speak(utterance);

        } catch (error) {

            this.currentUtterance = null;
            this.speaking = false;

            onError?.("Unable to play the reply.");
            onEnd?.();
        }
    }

    stopSpeaking() {

        this.currentUtterance = null;
        this.speaking = false;

        if (this.synthesisSupported) {
            this.synthesis.cancel();
        }
    }

    stopAll() {
        this.cancelListening();
        this.stopSpeaking();
    }
}

window.careVoice = new VoiceController();