import { useCallback, useEffect, useRef, useState } from "react";

type Props = {
  open: boolean;
  onClose: () => void;
  onCapture: (file: File) => void;
};

export default function CameraCapture({ open, onClose, onCapture }: Props) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [starting, setStarting] = useState(false);
  const [ready, setReady] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);

  const stopStream = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setReady(false);
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  useEffect(() => {
    if (!open) {
      stopStream();
      setCameraError(null);
      return;
    }

    let cancelled = false;
    setStarting(true);
    setCameraError(null);
    setReady(false);

    async function start() {
      if (!navigator.mediaDevices?.getUserMedia) {
        setCameraError("Camera API is not available in this browser.");
        setStarting(false);
        return;
      }

      const constraints: MediaStreamConstraints[] = [
        {
          video: {
            facingMode: { ideal: "environment" },
            width: { ideal: 1920 },
            height: { ideal: 1080 },
          },
          audio: false,
        },
        { video: { facingMode: "user" }, audio: false },
        { video: true, audio: false },
      ];

      for (const c of constraints) {
        try {
          const stream = await navigator.mediaDevices.getUserMedia(c);
          if (cancelled) {
            stream.getTracks().forEach((t) => t.stop());
            return;
          }
          streamRef.current = stream;
          if (videoRef.current) {
            videoRef.current.srcObject = stream;
            await videoRef.current.play();
          }
          setReady(true);
          setStarting(false);
          return;
        } catch {
          continue;
        }
      }

      if (!cancelled) {
        setCameraError(
          "Could not open the camera. Allow permission, use HTTPS or localhost, or pick a photo from gallery.",
        );
        setStarting(false);
      }
    }

    void start();

    return () => {
      cancelled = true;
      stopStream();
    };
  }, [open, stopStream]);

  function handleClose() {
    stopStream();
    onClose();
  }

  function takePhoto() {
    const video = videoRef.current;
    if (!video || !video.videoWidth) return;

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0);

    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const file = new File([blob], `wardrobe-${Date.now()}.jpg`, {
          type: "image/jpeg",
        });
        stopStream();
        onCapture(file);
        onClose();
      },
      "image/jpeg",
      0.92,
    );
  }

  if (!open) return null;

  return (
    <div className="camera-overlay" role="dialog" aria-modal="true" aria-label="Camera">
      <div className="camera-panel">
        <header className="camera-header">
          <h2>Photograph item</h2>
          <button type="button" className="ghost" onClick={handleClose}>
            Cancel
          </button>
        </header>

        {starting && <p className="sub">Opening camera…</p>}
        {cameraError && <p className="error">{cameraError}</p>}

        <div className="camera-preview-wrap">
          <video
            ref={videoRef}
            className="camera-preview"
            playsInline
            muted
            autoPlay
          />
        </div>

        <button
          type="button"
          className="primary"
          disabled={starting || !!cameraError || !ready}
          onClick={takePhoto}
        >
          Capture
        </button>
        <p className="sub camera-tip">
          Lay the piece flat or hang it — one item per photo works best.
        </p>
      </div>
    </div>
  );
}