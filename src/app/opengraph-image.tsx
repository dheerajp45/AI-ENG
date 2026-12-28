import { ImageResponse } from "next/og";
import { SITE_NAME } from "@/lib/site";

export const alt = "AI Engineer Roadmap: an ordered path from zero to shipping AI features";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

// Ink on paper, with the site's one yellow marker. No green.
export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "80px 90px",
          background: "#fbfbf9",
          color: "#191917",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          <div
            style={{
              width: 64,
              height: 64,
              borderRadius: 12,
              background: "#191917",
              color: "#fbfbf9",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: 30,
              fontWeight: 700,
            }}
          >
            AI
          </div>
          <div style={{ fontSize: 34, fontWeight: 700 }}>{SITE_NAME}</div>
        </div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ fontSize: 84, fontWeight: 700, lineHeight: 1.05, letterSpacing: -2 }}>Become a production</div>
          <div style={{ display: "flex", fontSize: 84, fontWeight: 700, lineHeight: 1.05, letterSpacing: -2 }}>
            <span style={{ background: "#ffe45e", padding: "0 12px", marginLeft: -12 }}>AI engineer</span>
          </div>
          <div style={{ marginTop: 36, fontSize: 34, color: "#474742", maxWidth: 900 }}>
            An ordered path from zero to shipping AI features, with real projects along the way.
          </div>
        </div>
      </div>
    ),
    size,
  );
}
