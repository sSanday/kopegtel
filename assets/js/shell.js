/* Kerangka bersama: tanggal, jam (waktu server, zona Asia/Jakarta), banner backend mati.
 * Guard autentikasi ditangani oleh nav.js + apiFetch (401 → login).
 */
(function () {
  "use strict";

  function pad(n) {
    return String(n).padStart(2, "0");
  }

  let clockTimer = null;

  function startClock() {
    const clockEl = document.getElementById("clock");
    const todayEl = document.getElementById("today");

    // Selisih waktu server terhadap waktu lokal (sekali saat memuat).
    const me = window.__nmsMe || {};
    const serverOffsetMs = me.server_time ? new Date(me.server_time).getTime() - Date.now() : 0;
    const timeZone = me.timezone || "Asia/Jakarta";

    function render() {
      const now = new Date(Date.now() + serverOffsetMs);
      if (clockEl) {
        clockEl.textContent = new Intl.DateTimeFormat("id-ID", {
          hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false, timeZone,
        }).format(now);
        clockEl.title = `Waktu server (${timeZone})`;
      }
      if (todayEl) {
        todayEl.textContent = new Intl.DateTimeFormat("id-ID", {
          weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone,
        }).format(now);
      }
    }

    if (clockTimer !== null) window.clearInterval(clockTimer);
    render();
    clockTimer = window.setInterval(render, 1000);
  }

  function buildBanner() {
    if (document.getElementById("backend-down-banner")) return;
    const banner = document.createElement("div");
    banner.id = "backend-down-banner";
    banner.className = "backend-banner";
    banner.setAttribute("role", "alert");
    banner.hidden = true;
    banner.innerHTML =
      '<span class="backend-banner__text">Server tidak dapat dihubungi. Periksa koneksi atau backend NMS.</span>' +
      '<button class="btn btn--ghost backend-banner__retry" type="button">Coba lagi</button>';
    banner.querySelector(".backend-banner__retry").addEventListener("click", () => {
      window.location.reload();
    });
    document.body.prepend(banner);

    window.addEventListener("nms:backend-down", () => {
      banner.hidden = false;
    });
    window.addEventListener("nms:backend-up", () => {
      banner.hidden = true;
    });
  }

  /* Aura dan ring pointer untuk halaman operasional.
   * Hanya aktif untuk mouse/trackpad presisi dan berhenti total
   * saat prefers-reduced-motion aktif. Native cursor tetap dipakai.
   */
  function initPointerFx() {
    const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)");
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const IDLE_MS = 1100;

    let aura = null;
    let ring = null;
    let raf = null;
    let idleTimer = null;
    let targetX = 0;
    let targetY = 0;
    let ringX = 0;
    let ringY = 0;
    let auraX = 0;
    let auraY = 0;
    let started = false;

    function frame() {
      raf = null;

      ringX += (targetX - ringX) * 0.34;
      ringY += (targetY - ringY) * 0.34;
      auraX += (targetX - auraX) * 0.09;
      auraY += (targetY - auraY) * 0.09;

      ring.style.transform = `translate3d(${ringX}px, ${ringY}px, 0)`;
      aura.style.transform = `translate3d(${auraX}px, ${auraY}px, 0)`;

      const ringMoving =
        Math.abs(targetX - ringX) > 0.12 || Math.abs(targetY - ringY) > 0.12;
      const auraMoving =
        Math.abs(targetX - auraX) > 0.12 || Math.abs(targetY - auraY) > 0.12;
      if (ringMoving || auraMoving) raf = window.requestAnimationFrame(frame);
    }

    function clearIdle() {
      if (idleTimer !== null) {
        window.clearTimeout(idleTimer);
        idleTimer = null;
      }
    }

    function deactivate() {
      clearIdle();
      started = false;
      document.body.classList.remove("is-pointer-active");
      if (raf) {
        window.cancelAnimationFrame(raf);
        raf = null;
      }
    }

    function activate() {
      clearIdle();
      document.body.classList.add("is-pointer-active");
      idleTimer = window.setTimeout(deactivate, IDLE_MS);
    }

    function onMove(event) {
      if (event.pointerType && event.pointerType !== "mouse") return;

      targetX = event.clientX;
      targetY = event.clientY;

      if (!started) {
        ringX = auraX = targetX;
        ringY = auraY = targetY;
        ring.style.transform = `translate3d(${ringX}px, ${ringY}px, 0)`;
        aura.style.transform = `translate3d(${auraX}px, ${auraY}px, 0)`;
        started = true;
      }

      activate();
      if (!raf) raf = window.requestAnimationFrame(frame);
    }

    function onOver(event) {
      if (!ring) return;
      const interactive = event.target.closest?.(
        "a, button, input, textarea, select, label, summary, [role='button'], [role='tab']"
      );
      ring.classList.toggle("is-active", Boolean(interactive));
    }

    function onDown() {
      if (ring) ring.classList.add("is-pressed");
    }

    function onUp() {
      if (ring) ring.classList.remove("is-pressed");
    }

    function onLeave(event) {
      if (!event.relatedTarget) deactivate();
    }

    function init() {
      if (ring || !finePointer.matches || reducedMotion.matches) return;

      aura = document.createElement("div");
      aura.className = "pointer-aura";
      aura.setAttribute("aria-hidden", "true");

      ring = document.createElement("div");
      ring.className = "pointer-ring";
      ring.setAttribute("aria-hidden", "true");

      document.body.prepend(aura);
      document.body.append(ring);
      document.body.classList.add("has-pointer-aura");

      window.addEventListener("pointermove", onMove, { passive: true });
      document.addEventListener("pointerover", onOver, { passive: true });
      document.addEventListener("pointerdown", onDown, { passive: true });
      document.addEventListener("pointerup", onUp, { passive: true });
      document.addEventListener("pointercancel", onUp, { passive: true });
      document.documentElement.addEventListener("mouseleave", onLeave);
      window.addEventListener("blur", deactivate);
    }

    function destroy() {
      if (!ring) return;

      window.removeEventListener("pointermove", onMove);
      document.removeEventListener("pointerover", onOver);
      document.removeEventListener("pointerdown", onDown);
      document.removeEventListener("pointerup", onUp);
      document.removeEventListener("pointercancel", onUp);
      document.documentElement.removeEventListener("mouseleave", onLeave);
      window.removeEventListener("blur", deactivate);

      clearIdle();
      if (raf) window.cancelAnimationFrame(raf);
      raf = null;
      aura.remove();
      ring.remove();
      aura = null;
      ring = null;
      started = false;
      document.body.classList.remove("has-pointer-aura", "is-pointer-active");
    }

    function sync() {
      if (finePointer.matches && !reducedMotion.matches) init();
      else destroy();
    }

    finePointer.addEventListener("change", sync);
    reducedMotion.addEventListener("change", sync);
    sync();
  }

  buildBanner();
  initPointerFx();
  window.addEventListener("nms:me-ready", startClock);
  // Fallback bila nav.js selesai sebelum listener terpasang.
  if (window.__nmsMe) startClock();
})();
