import { useCallback, useEffect, useState } from "react";
import { api, JOB_CANCELLED_EVENT } from "@/lib/pywebview";
import { useBootstrap } from "@/hooks/useBootstrap";
import { useAlertConfirm } from "@/hooks/useAlertConfirm";

export interface TranslateStatus {
  text: string;
  color: string;
}

// Mirrors app.js's Translate-tab state/logic (app.js:338-388): runTranslate(), the
// window.onTranslateDone/onTranslateError push handlers, and clearTranslate().
export function useTranslate(onError: (message: string) => void) {
  const { boot } = useBootstrap();
  const { alert } = useAlertConfirm();

  const [original, setOriginal] = useState("");
  const [output, setOutput] = useState("");
  const [status, setStatusState] = useState<TranslateStatus>({ text: "", color: "gray" });
  const [busy, setBusy] = useState(false);

  const setStatus = useCallback((text: string, color: string) => setStatusState({ text, color }), []);

  const run = useCallback(
    (text: string) => {
      if (boot.config.auth_method === "api_key" && !boot.config.api_key) {
        void alert(boot.strings.NO_API_KEY + "\n\n" + boot.strings.CONFIGURE_API_KEY);
        return;
      }
      setOriginal(text);
      setOutput("");
      setStatus(boot.strings.TRANSLATING, "blue");
      setBusy(true);
      // Same as usePolish: a run the backend refuses, or a call that fails outright, never
      // reports back through the pushes below, so undo the busy state here.
      const failed = (message: string) => {
        setStatus("", "gray");
        setBusy(false);
        void alert(message);
      };
      api()
        .translate(text)
        .then((res) => {
          if (res.ok) return;
          failed(
            res.error === "no_api_key"
              ? boot.strings.NO_API_KEY + "\n\n" + boot.strings.CONFIGURE_API_KEY
              : boot.strings.EMPTY + "\n\n" + boot.strings.ENTER_TEXT_TO_TRANSLATE
          );
        })
        .catch((e: unknown) => failed(String(e)));
    },
    [boot, alert, setStatus]
  );

  useEffect(() => {
    // No late-result guard here (unlike Polish): Api.translate() in api.py never echoes the
    // original text back to onTranslateDone/onTranslateError, so there's nothing to compare
    // against. None is needed either: starting a translate terminates the previous one on
    // the Python side, and a terminated run never pushes a result.
    window.onTranslateDone = (result) => {
      setOutput(result);
      setStatus(boot.strings.TRANSLATION_READY, "green");
      setBusy(false);
    };
    window.onTranslateError = (error) => {
      setStatus(boot.strings.ERROR, "red");
      setBusy(false);
      onError(error);
    };
    return () => {
      delete window.onTranslateDone;
      delete window.onTranslateError;
    };
  }, [boot, onError, setStatus]);

  // Terminated by a Polish starting in the other tab - see the matching effect in usePolish.
  useEffect(() => {
    const onCancelled = (e: Event) => {
      if ((e as CustomEvent<string>).detail !== "translate") return;
      setStatus("", "gray");
      setBusy(false);
    };
    window.addEventListener(JOB_CANCELLED_EVENT, onCancelled);
    return () => window.removeEventListener(JOB_CANCELLED_EVENT, onCancelled);
  }, [setStatus]);

  // Terminates the run in flight, keeping the text so it can be edited and sent again.
  // setBusy(false) has to happen here: the terminated run never reports back.
  const stop = useCallback(() => {
    void api().cancel_job("translate");
    setStatus("", "gray");
    setBusy(false);
  }, [setStatus]);

  const clear = useCallback(() => {
    stop();
    setOriginal("");
    setOutput("");
  }, [stop]);

  return { original, setOriginal, output, status, busy, run, stop, clear };
}
