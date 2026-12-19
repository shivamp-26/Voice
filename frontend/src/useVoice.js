import { record } from "./record";
import { useRef, useState, useEffect } from "react";
import { api } from "./api";
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const synth = window.speechSynthesis;
export function useVoice() {
  const [status, set] = useState("Ready"),
    [messages, show] = useState([]),
    [error, warn] = useState(""),
    [partial, hear] = useState("");
  const [lang, language] = useState(localStorage.lang || "auto"),
    [sound, mute] = useState(localStorage.sound !== "false");
  const [available, enable] = useState(false),
    [offline, choose] = useState(localStorage.offline === "true");
  const local = available && offline && lang !== "hi";
  const rec = useRef(),
    utter = useRef(),
    busy = useRef(false);
  useEffect(() => {
    localStorage.lang = lang;
    localStorage.sound = sound;
  }, [lang, sound]);
  function stop() {
    utter.current = null;
    synth?.cancel();
    if (rec.current) {
      rec.current.discard = true;
      rec.current.abort();
      rec.current = null;
    }
    hear("");
    if (!busy.current) set("Ready");
  }
  function fail(msg) {
    set("Error");
    warn(msg);
  }
  function speak(text) {
    if (!sound || !synth) return;
    const u = new SpeechSynthesisUtterance(text.slice(0, 300));
    u.lang = /[ऀ-ॿ]/.test(text) ? "hi-IN" : "en-IN";
    u.onstart = () => {
      if (utter.current === u) set("Speaking");
    };
    u.onend = () => {
      if (utter.current === u) {
        utter.current = null;
        set("Ready");
      }
    };
    u.onerror = () => {
      if (utter.current === u)
        fail("Audio unavailable. Read the response below.");
    };
    utter.current = u;
    synth.speak(u);
  }
  async function send(raw, reset = false) {
    const message = raw.trim();
    if (busy.current || (!reset && !message)) return;
    stop();
    busy.current = true;
    warn("");
    set("Processing");
    if (!reset) show((m) => [...m, { user: true, text: message }]);
    try {
      const data = await api(
        "chat",
        reset ? "DELETE" : "POST",
        reset ? undefined : { message, language: lang },
      );
      set("Ready");
      if (reset) show([]);
      else {
        show((m) => [...m, data]);
        speak(data.speech || data.text);
      }
    } catch (e) {
      fail(e.message);
    } finally {
      busy.current = false;
    }
  }
  function mic() {
    if (busy.current) return;
    if (rec.current) {
      rec.current.stop();
      return;
    }
    stop();
    warn("");
    if (local) {
      rec.current = record(
        () => set("Listening"),
        () => set("Processing"),
        (text) => {
          rec.current = null;
          if (text) send(text);
          else fail("No speech detected. Try again.");
        },
        (msg) => {
          rec.current = null;
          fail(msg);
        },
      );
      return;
    }
    if (!Recognition)
      return fail("Speech input unavailable. Use Chrome or type below.");
    const r = new Recognition();
    rec.current = r;
    r.lang =
      lang === "hi"
        ? "hi-IN"
        : lang === "en"
          ? "en-IN"
          : navigator.language.startsWith("hi")
            ? "hi-IN"
            : "en-IN";
    r.interimResults = true;
    r.onstart = () => {
      if (!r.discard) set("Listening");
    };
    r.onresult = (e) => {
      if (!r.discard) {
        r.transcript = Array.from(e.results, (x) => x[0].transcript).join(" ");
        hear(r.transcript);
      }
    };
    r.onerror = (e) => {
      if (!r.discard) {
        r.failed = true;
        fail(
          e.error === "not-allowed"
            ? "Allow microphone access in site settings."
            : "Speech input failed (" + e.error + "). Try again or type below.",
        );
      }
    };
    r.onend = () => {
      if (r.discard) return;
      rec.current = null;
      hear("");
      if (!r.failed) {
        if (r.transcript) send(r.transcript);
        else
          fail(
            "No speech detected. Try again or use local English in Settings.",
          );
      }
    };
    setTimeout(() => {
      if (rec.current === r && !r.transcript && !r.failed) {
        stop();
        fail(
          "No speech received. Check microphone permissions and network or type below.",
        );
      }
    }, 9000);
    try {
      r.start();
    } catch {
      rec.current = null;
      fail("Unable to start microphone.");
    }
  }
  return {
    status,
    error,
    partial,
    messages,
    send,
    mic,
    stop,
    lang,
    language,
    sound,
    toggle: () => {
      stop();
      mute(!sound);
    },
    available,
    enable,
    local,
    offline,
    choose: (value) => {
      stop();
      choose(value);
      localStorage.offline = value;
    },
    supported: !!Recognition || local,
  };
}
