<script setup lang="ts">
import html2canvas from "html2canvas";
import { jsPDF } from "jspdf";
import { computed, ref } from "vue";

type ExportType = "pdf" | "png";

const props = withDefaults(
  defineProps<{
    targetId?: string;
    destination?: string;
    startDate?: string;
  }>(),
  {
    targetId: "trip-export-area",
    destination: "旅行计划",
    startDate: "",
  },
);

const exporting = ref<ExportType | null>(null);
const errorMessage = ref("");

const isExporting = computed(() => exporting.value !== null);

async function exportPdf() {
  await runExport("pdf", async (canvas) => {
    const pdf = new jsPDF({
      orientation: "portrait",
      unit: "mm",
      format: "a4",
    });

    const margin = 8;
    const pageWidth = pdf.internal.pageSize.getWidth();
    const pageHeight = pdf.internal.pageSize.getHeight();
    const printableWidth = pageWidth - margin * 2;
    const printableHeight = pageHeight - margin * 2;
    const imageHeight = (canvas.height * printableWidth) / canvas.width;
    const imageData = canvas.toDataURL("image/png");

    let heightLeft = imageHeight;
    let renderedHeight = 0;

    pdf.addImage(imageData, "PNG", margin, margin, printableWidth, imageHeight, undefined, "FAST");
    heightLeft -= printableHeight;
    renderedHeight += printableHeight;

    while (heightLeft > 0) {
      pdf.addPage();
      pdf.addImage(
        imageData,
        "PNG",
        margin,
        margin - renderedHeight,
        printableWidth,
        imageHeight,
        undefined,
        "FAST",
      );
      heightLeft -= printableHeight;
      renderedHeight += printableHeight;
    }

    downloadBlob(pdf.output("blob"), buildFileName("pdf"));
  });
}

async function exportPng() {
  await runExport("png", async (canvas) => {
    const blob = await canvasToBlob(canvas);
    downloadBlob(blob, buildFileName("png"));
  });
}

async function runExport(type: ExportType, handler: (canvas: HTMLCanvasElement) => Promise<void>) {
  if (isExporting.value) {
    return;
  }

  exporting.value = type;
  errorMessage.value = "";

  try {
    const canvas = await captureExportArea();
    await handler(canvas);
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : "导出失败，请稍后重试";
  } finally {
    exporting.value = null;
  }
}

async function captureExportArea() {
  const target = document.getElementById(props.targetId);
  if (!(target instanceof HTMLElement)) {
    throw new Error("未找到可导出的旅行计划内容");
  }

  updateExportTime(target);
  target.classList.add("export-mode");

  try {
    await waitForNextFrame();
    await waitForExportAssets(target);

    return await html2canvas(target, {
      backgroundColor: "#ffffff",
      scale: Math.min(window.devicePixelRatio || 1, 2),
      useCORS: true,
      allowTaint: false,
      logging: false,
      scrollX: 0,
      scrollY: -window.scrollY,
      windowWidth: Math.max(document.documentElement.clientWidth, target.scrollWidth),
      windowHeight: Math.max(document.documentElement.clientHeight, target.scrollHeight),
    });
  } finally {
    target.classList.remove("export-mode");
  }
}

function updateExportTime(target: HTMLElement) {
  const exportTime = new Intl.DateTimeFormat("zh-CN", {
    dateStyle: "medium",
    timeStyle: "short",
    hour12: false,
  }).format(new Date());

  target.querySelectorAll<HTMLElement>("[data-export-time]").forEach((element) => {
    element.textContent = exportTime;
  });
}

function waitForNextFrame() {
  return new Promise<void>((resolve) => {
    window.requestAnimationFrame(() => resolve());
  });
}

async function waitForExportAssets(target: HTMLElement) {
  await waitForAsyncExportPanels(target);
  await waitForImages(target);
  await waitForNextFrame();
}

async function waitForAsyncExportPanels(target: HTMLElement) {
  const startedAt = Date.now();
  while (
    target.querySelector('[data-export-map-loading="true"]') ||
    target.querySelector('[data-export-route-loading="true"]') ||
    target.querySelector('[data-export-review-loading="true"]') ||
    target.querySelector('[data-export-explanation-loading="true"]')
  ) {
    if (Date.now() - startedAt > 9000) {
      break;
    }
    await wait(200);
  }
}

async function waitForImages(target: HTMLElement) {
  const images = Array.from(target.querySelectorAll("img"));
  await Promise.all(images.map((image) => waitForImage(image)));
}

function waitForImage(image: HTMLImageElement) {
  if (image.complete && image.naturalWidth > 0) {
    return Promise.resolve();
  }

  return new Promise<void>((resolve) => {
    let settled = false;
    const cleanup = () => {
      if (settled) {
        return;
      }
      settled = true;
      window.clearTimeout(timer);
      image.removeEventListener("load", cleanup);
      image.removeEventListener("error", cleanup);
      resolve();
    };
    const timer = window.setTimeout(cleanup, 5000);

    image.addEventListener("load", cleanup, { once: true });
    image.addEventListener("error", cleanup, { once: true });
  });
}

function wait(milliseconds: number) {
  return new Promise<void>((resolve) => {
    window.setTimeout(resolve, milliseconds);
  });
}

function canvasToBlob(canvas: HTMLCanvasElement) {
  return new Promise<Blob>((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (!blob) {
        reject(new Error("PNG 图片生成失败"));
        return;
      }

      resolve(blob);
    }, "image/png");
  });
}

function downloadBlob(blob: Blob, fileName: string) {
  const downloadUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = downloadUrl;
  link.download = fileName;
  link.rel = "noopener";
  document.body.appendChild(link);
  link.click();
  link.remove();

  window.setTimeout(() => {
    URL.revokeObjectURL(downloadUrl);
  }, 30_000);
}

function buildFileName(extension: "pdf" | "png") {
  const destination = sanitizeFilePart(props.destination || "旅行计划");
  const startDate = sanitizeFilePart(props.startDate || "未定日期");
  return `${destination}_${startDate}_旅行计划.${extension}`;
}

function sanitizeFilePart(value: string) {
  return value.trim().replace(/[\\/:*?"<>|]/g, "-") || "旅行计划";
}
</script>

<template>
  <div class="export-actions no-export">
    <div class="export-button-row">
      <button type="button" class="secondary-button" :disabled="isExporting" data-testid="export-pdf" @click="exportPdf">
        {{ exporting === "pdf" ? "PDF 导出中..." : "导出 PDF" }}
      </button>
      <button type="button" class="ghost-button" :disabled="isExporting" data-testid="export-png" @click="exportPng">
        {{ exporting === "png" ? "PNG 导出中..." : "导出 PNG" }}
      </button>
    </div>
    <p v-if="errorMessage" class="export-error">{{ errorMessage }}</p>
  </div>
</template>
