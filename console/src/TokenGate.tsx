import { useState } from "react";
import { Button, Input, Modal } from "glisse";
import { api, writeToken } from "./api";
import type { Translate } from "./i18n";
import { errorText } from "./ui";

export default function TokenGate(props: {
  open: boolean;
  canClose?: boolean;
  onClose?: () => void;
  onDone: (token: string) => void;
  t: Translate;
}) {
  const { open, canClose = false, onClose, onDone, t } = props;
  const [value, setValue] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    const token = value.trim();
    if (!token) {
      setError(t("msg_unauthorized"));
      return;
    }
    setBusy(true);
    setError("");
    try {
      await api("/api/admin/status", { token });
      writeToken(token);
      setValue("");
      onDone(token);
    } catch (failure) {
      setError(errorText(failure));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      open={open}
      dismissible={canClose}
      closeButton={canClose}
      onOpenChange={(next) => {
        if (!next && canClose) onClose?.();
      }}
      size="sm"
      title={t("field_token")}
      footer={
        <>
          {canClose && <Button onClick={onClose}>{t("action_cancel")}</Button>}
          <Button variant="filled" loading={busy} onClick={submit}>{t("action_save")}</Button>
        </>
      }
    >
      <div className="lg-stack">
        <p className="lg-note">{t("msg_unauthorized")}</p>
        <Input
          aria-label={t("field_token")}
          type="password"
          value={value}
          onValueChange={setValue}
          placeholder="X-Studio-Token"
        />
        {error && <p className="lg-error">{error}</p>}
      </div>
    </Modal>
  );
}
