export interface SyntheticSample {
  id: string;
  label: string;
  description: string;
}

export const SYNTHETIC_SAMPLES: readonly SyntheticSample[] = [
  {
    id: "uniform-gray",
    label: "Uniform gray field",
    description: "Flat 224×224 grayscale synthetic test pattern.",
  },
  {
    id: "checkerboard",
    label: "High-contrast checker",
    description: "Synthetic checkerboard used only to exercise the upload path.",
  },
  {
    id: "radial-disk",
    label: "Radial gradient disk",
    description: "Synthetic radial pattern. Not a CT scan and not a clinical image.",
  },
] as const;

function paintSample(context: CanvasRenderingContext2D, sampleId: string, size: number): void {
  if (sampleId === "checkerboard") {
    const cell = 16;
    for (let y = 0; y < size; y += cell) {
      for (let x = 0; x < size; x += cell) {
        const dark = ((x / cell) + (y / cell)) % 2 === 0;
        context.fillStyle = dark ? "#18354A" : "#D6E4EF";
        context.fillRect(x, y, cell, cell);
      }
    }
    return;
  }

  if (sampleId === "radial-disk") {
    const gradient = context.createRadialGradient(
      size / 2,
      size / 2,
      8,
      size / 2,
      size / 2,
      size / 2,
    );
    gradient.addColorStop(0, "#F5F7FA");
    gradient.addColorStop(0.55, "#426C94");
    gradient.addColorStop(1, "#18354A");
    context.fillStyle = gradient;
    context.fillRect(0, 0, size, size);
    return;
  }

  context.fillStyle = "#8A9BAA";
  context.fillRect(0, 0, size, size);
}

export async function createSyntheticPngFile(sampleId: string): Promise<File> {
  const size = 224;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext("2d");
  if (!context) {
    throw new Error("Canvas is unavailable in this browser.");
  }
  paintSample(context, sampleId, size);

  const blob = await new Promise<Blob>((resolve, reject) => {
    canvas.toBlob((value) => {
      if (value) {
        resolve(value);
        return;
      }
      reject(new Error("Unable to generate a synthetic PNG sample."));
    }, "image/png");
  });

  return new File([blob], `synthetic-${sampleId}.png`, { type: "image/png" });
}
