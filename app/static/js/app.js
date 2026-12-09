/* Learn2Earn Interactive UI Engine: Theme Toggle, Toasts, Ripples, Count-Up, Rings, AI Mentor & Guided Tour */

window.showToast = function (title, message, variant = "primary") {
    const container = document.getElementById("toastContainer");
    if (!container || typeof bootstrap === "undefined") return;

    const iconMap = {
        success: "bi-check-circle-fill text-success",
        warning: "bi-trophy-fill text-warning",
        danger: "bi-exclamation-triangle-fill text-danger",
        info: "bi-stars text-info",
        primary: "bi-bell-fill text-primary",
    };
    const toastEl = document.createElement("div");
    toastEl.className = "toast border-0 shadow-lg rounded-4 mb-2";
    toastEl.setAttribute("role", "status");
    toastEl.innerHTML = `
        <div class="toast-header border-0 rounded-top-4">
            <i class="bi ${iconMap[variant] || iconMap.primary} me-2"></i>
            <strong class="me-auto">${title}</strong>
            <button type="button" class="btn-close" data-bs-dismiss="toast" aria-label="Close"></button>
        </div>
        <div class="toast-body small">${message}</div>
    `;
    container.appendChild(toastEl);
    const bsToast = new bootstrap.Toast(toastEl, { delay: 4200 });
    bsToast.show();
    toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
};

document.addEventListener("DOMContentLoaded", () => {
    const csrfToken = document.querySelector("meta[name='csrf-token']")?.getAttribute("content") || "";

    // 1. AOS Scroll Animations
    if (typeof AOS !== "undefined") {
        AOS.init({ duration: 600, once: true, offset: 40 });
    }

    // 2. Dark / Light Theme Toggle (persisted in localStorage)
    const themeToggleBtn = document.getElementById("themeToggleBtn");
    const themeIcon = document.getElementById("themeIcon");
    function applyTheme(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        localStorage.setItem("l2e-theme", theme);
        if (themeIcon) {
            themeIcon.className = theme === "dark" ? "bi bi-sun-fill text-warning" : "bi bi-moon-stars-fill";
        }
        window.dispatchEvent(new CustomEvent("l2e:themechange", { detail: { theme } }));
    }
    const savedTheme = localStorage.getItem("l2e-theme") || "light";
    applyTheme(savedTheme);
    if (themeToggleBtn) {
        themeToggleBtn.addEventListener("click", () => {
            const current = document.documentElement.getAttribute("data-theme") || "light";
            applyTheme(current === "dark" ? "light" : "dark");
        });
    }

    // 3. Button Ripple Micro-interaction
    document.addEventListener("click", (e) => {
        const btn = e.target.closest(".btn");
        if (!btn) return;
        const rect = btn.getBoundingClientRect();
        const circle = document.createElement("span");
        const diameter = Math.max(rect.width, rect.height);
        circle.style.width = circle.style.height = `${diameter}px`;
        circle.style.left = `${e.clientX - rect.left - diameter / 2}px`;
        circle.style.top = `${e.clientY - rect.top - diameter / 2}px`;
        circle.className = "ripple-wave";
        btn.querySelectorAll(".ripple-wave").forEach((el) => el.remove());
        btn.appendChild(circle);
    });

    // 4. Count-Up Numbers
    document.querySelectorAll(".count-up").forEach((el) => {
        const target = parseFloat(el.getAttribute("data-target") || "0");
        const decimals = parseInt(el.getAttribute("data-decimals") || "0", 10);
        const suffix = el.getAttribute("data-suffix") || "";
        const prefix = el.getAttribute("data-prefix") || "";
        const duration = 750;
        const start = performance.now();
        function step(now) {
            const progress = Math.min(1, (now - start) / duration);
            const eased = 1 - Math.pow(1 - progress, 3);
            const val = (target * eased).toFixed(decimals);
            el.textContent = `${prefix}${val}${suffix}`;
            if (progress < 1) requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
    });

    // 5. Animated Circular SVG Progress Rings
    document.querySelectorAll(".progress-ring-circle").forEach((circle) => {
        const radius = parseFloat(circle.getAttribute("r") || "40");
        const circumference = 2 * Math.PI * radius;
        const percent = Math.max(0, Math.min(100, parseFloat(circle.getAttribute("data-percent") || "0")));
        circle.style.strokeDasharray = `${circumference} ${circumference}`;
        circle.style.strokeDashoffset = `${circumference}`;
        setTimeout(() => {
            circle.style.strokeDashoffset = `${circumference - (percent / 100) * circumference}`;
        }, 100);
    });

    // 6. Multi-Step Animated Loader on Quiz Generation
    const overlay = document.getElementById("globalLoadingOverlay");
    const overlayText = document.getElementById("loadingOverlayText");
    const loaderSteps = [
        "Reading document & extracting chunks...",
        "Finding key Data Science concepts...",
        "Writing MCQs, hints & explanations...",
    ];
    function startAnimatedLoader(customMsg) {
        if (!overlay) return;
        overlay.classList.add("show");
        let idx = 0;
        if (overlayText) overlayText.textContent = customMsg || loaderSteps[0];
        const interval = setInterval(() => {
            idx = (idx + 1) % loaderSteps.length;
            if (overlayText) overlayText.textContent = loaderSteps[idx];
        }, 1200);
        window.addEventListener("pagehide", () => clearInterval(interval), { once: true });
    }
    document.querySelectorAll("form[data-loading='true']").forEach((form) => {
        form.addEventListener("submit", () => startAnimatedLoader(form.getAttribute("data-loading-msg")));
    });
    document.querySelectorAll("a[data-loading='true']").forEach((link) => {
        link.addEventListener("click", () => startAnimatedLoader(link.getAttribute("data-loading-msg")));
    });

    // 7. Floating AI Mentor Chat Widget
    const mentorFab = document.getElementById("mentorFab");
    const mentorPanel = document.getElementById("mentorPanel");
    const mentorClose = document.getElementById("mentorCloseBtn");
    const mentorForm = document.getElementById("mentorForm");
    const mentorInput = document.getElementById("mentorInput");
    const mentorMessages = document.getElementById("mentorMessages");

    function appendMentorMsg(htmlText, sender) {
        if (!mentorMessages) return;
        const div = document.createElement("div");
        div.className = `mentor-msg ${sender}`;
        // Simple bold markdown formatting (**text**)
        const formatted = htmlText
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
        div.innerHTML = formatted;
        mentorMessages.appendChild(div);
        mentorMessages.scrollTop = mentorMessages.scrollHeight;
    }

    async function sendMentorQuestion(text) {
        const clean = (text || "").trim();
        if (!clean || !mentorMessages) return;
        appendMentorMsg(clean, "user");
        if (mentorInput) mentorInput.value = "";

        const typingEl = document.createElement("div");
        typingEl.className = "mentor-msg bot";
        typingEl.innerHTML = `<div class="typing-dots"><span></span><span></span><span></span></div>`;
        mentorMessages.appendChild(typingEl);
        mentorMessages.scrollTop = mentorMessages.scrollHeight;

        try {
            const resp = await fetch("/mentor/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": csrfToken,
                },
                body: JSON.stringify({ message: clean }),
            });
            const data = await resp.json();
            typingEl.remove();
            appendMentorMsg(data.reply || "Keep practicing! Focus on your weakest topic next.", "bot");
        } catch (err) {
            typingEl.remove();
            appendMentorMsg("Could not reach the mentor right now. Please try again.", "bot");
        }
    }

    if (mentorFab && mentorPanel) {
        mentorFab.addEventListener("click", () => mentorPanel.classList.toggle("open"));
    }
    if (mentorClose && mentorPanel) {
        mentorClose.addEventListener("click", () => mentorPanel.classList.remove("open"));
    }
    if (mentorForm) {
        mentorForm.addEventListener("submit", (e) => {
            e.preventDefault();
            sendMentorQuestion(mentorInput.value);
        });
    }
    document.querySelectorAll(".mentor-quick-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
            if (mentorPanel && !mentorPanel.classList.contains("open")) mentorPanel.classList.add("open");
            sendMentorQuestion(chip.getAttribute("data-prompt"));
        });
    });

    // 8. Guided Demo Tour (useful for live hackathon presentation)
    const startTourBtn = document.getElementById("startTourBtn");
    const tourPopover = document.getElementById("tourPopover");
    const tourTitle = document.getElementById("tourTitle");
    const tourBody = document.getElementById("tourBody");
    const tourCounter = document.getElementById("tourCounter");
    const tourNextBtn = document.getElementById("tourNextBtn");
    const tourPrevBtn = document.getElementById("tourPrevBtn");
    const tourCloseBtn = document.getElementById("tourCloseBtn");

    let tourSteps = [];
    let tourIdx = 0;

    function buildTourSteps() {
        const candidates = [
            {
                sel: ".l2e-navbar",
                title: "Navigation & Gamification Bar",
                body: "Track your live XP level, daily study flame, dark/light mode, and switch cleanly across Dashboard, Quiz, and Internships.",
            },
            {
                sel: "[data-tour='kpi-grid']",
                title: "Progress & Study Streak KPIs",
                body: "Animated metrics show total quizzes, average accuracy, strongest vs. weakest topic, and active study streak.",
            },
            {
                sel: "[data-tour='heatmap-card']",
                title: "12-Week Activity Heatmap & Badges",
                body: "GitHub-style consistency grid paired with XP levels and unlockable achievement badges.",
            },
            {
                sel: "[data-tour='what-if-panel']",
                title: "Signature What-If Skill Simulator",
                body: "Toggle skills you plan to learn and watch every internship's TF-IDF match percentage animate upward in real time!",
            },
            {
                sel: "[data-tour='upload-card']",
                title: "Drag & Drop AI Quiz Generator",
                body: "Drop any Data Science PDF or paste notes to generate 5–15 MCQs with lifelines and Flashcard revision mode.",
            },
            {
                sel: "#mentorFab",
                title: "Context-Aware AI Mentor",
                body: "Ask career or study questions anytime—your mentor uses your profile, weak topics, and target internships.",
            },
        ];
        return candidates.filter((c) => document.querySelector(c.sel));
    }

    function clearTourHighlight() {
        document.querySelectorAll(".tour-highlight").forEach((el) => el.classList.remove("tour-highlight"));
    }

    function showTourStep(idx) {
        clearTourHighlight();
        if (!tourSteps.length || !tourPopover) return;
        tourIdx = Math.max(0, Math.min(tourSteps.length - 1, idx));
        const step = tourSteps[tourIdx];
        const target = document.querySelector(step.sel);
        if (target) {
            target.classList.add("tour-highlight");
            target.scrollIntoView({ behavior: "smooth", block: "center" });
        }
        tourTitle.textContent = step.title;
        tourBody.textContent = step.body;
        tourCounter.textContent = `Step ${tourIdx + 1} of ${tourSteps.length}`;
        tourPrevBtn.disabled = tourIdx === 0;
        tourNextBtn.textContent = tourIdx === tourSteps.length - 1 ? "Finish" : "Next";
        tourPopover.classList.add("show");
    }

    function endTour() {
        clearTourHighlight();
        if (tourPopover) tourPopover.classList.remove("show");
    }

    if (startTourBtn) {
        startTourBtn.addEventListener("click", () => {
            tourSteps = buildTourSteps();
            if (tourSteps.length) showTourStep(0);
        });
    }
    if (tourNextBtn) {
        tourNextBtn.addEventListener("click", () => {
            if (tourIdx >= tourSteps.length - 1) endTour();
            else showTourStep(tourIdx + 1);
        });
    }
    if (tourPrevBtn) tourPrevBtn.addEventListener("click", () => showTourStep(tourIdx - 1));
    if (tourCloseBtn) tourCloseBtn.addEventListener("click", endTour);
});
