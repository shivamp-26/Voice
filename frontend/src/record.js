export function record(start, finish, success, failure) {
  let recorder, stream, timeout;
  const close = () => {
    clearTimeout(timeout);
    stream?.getTracks().forEach((t) => t.stop());
  };
  const session = {
    stop() {
      if (recorder?.state === "recording") recorder.stop();
    },
    abort() {
      session.discard = true;
      session.stop();
      close();
    },
  };
  async function begin() {
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (session.discard) {
        close();
        return;
      }
      recorder = new MediaRecorder(stream);
      const chunks = [];
      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onstop = async () => {
        close();
        if (session.discard) return;
        finish();
        try {
          const ctx = new OfflineAudioContext(1, 1, 16000);
          const decoded = await ctx.decodeAudioData(
            await new Blob(chunks).arrayBuffer(),
          );
          const samples = Int16Array.from(
            decoded.getChannelData(0),
            (x) => 32767 * Math.max(-1, Math.min(1, x)),
          );
          const res = await fetch("/api/transcribe", {
            method: "POST",
            headers: { "Content-Type": "application/octet-stream" },
            body: samples,
            signal: AbortSignal.timeout(20000),
          });
          if (!res.ok) throw Error();
          const data = await res.json();
          if (!session.discard) success(data.text);
        } catch {
          if (!session.discard)
            failure(
              "Audio processing failed. Try again or use browser speech in Settings.",
            );
        }
      };
      recorder.start();
      start();
      timeout = setTimeout(session.stop, 29000);
    } catch {
      close();
      if (!session.discard)
        failure("Allow microphone access and use localhost or HTTPS.");
    }
  }
  begin();
  return session;
}
