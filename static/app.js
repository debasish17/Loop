const state = {
  tab: "studio",
  transcript: "Most creators lose 60% of viewers in the first 3 seconds. Here is the exact 3-second hook formula I used to double my retention. Try this on your next upload and watch the 1-hour curve.",
  videoTitle: "3-Second Hook Formula",
  videoFileName: "",
  brief: "",
  selectedPlatforms: ["instagram", "youtube"],
  captionVariants: [],
  captionsByPlatform: {},
  publishStatuses: [],
  activePostId: null,
  pulseTimer: null,
  pulseUpdatesCount: 0,
  dashboardData: null,
  sortBy: "views",
  sortDir: "desc",
  selectedPostDetail: null,
  coachData: null,
};

const PLATFORMS = ["instagram", "youtube", "tiktok", "linkedin"];

function setTab(tab) {
  state.tab = tab;
  if (state.pulseTimer && tab !== "pulse") {
    clearInterval(state.pulseTimer);
    state.pulseTimer = null;
  }
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    const active = btn.dataset.tab === tab;
    btn.className = `nav-btn py-2.5 flex flex-col items-center gap-0.5 ${
      active ? "text-indigo-400 font-semibold border-t-2 border-indigo-400" : "text-slate-400"
    }`;
  });
  render();
}

document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => setTab(btn.dataset.tab));
});

function render() {
  const main = document.getElementById("main-content");
  if (state.tab === "studio") renderStudio(main);
  else if (state.tab === "publish") renderPublish(main);
  else if (state.tab === "pulse") renderPulse(main);
  else if (state.tab === "dashboard") renderDashboard(main);
  else if (state.tab === "coach") renderCoach(main);
}

// 1. CAPTION STUDIO
function renderStudio(main) {
  main.innerHTML = `
    <div class="space-y-4">
      <div>
        <h1 class="text-lg font-semibold">Caption Studio</h1>
        <p class="text-xs text-slate-400">Upload a video or paste a transcript to generate 3 platform-adapted variants.</p>
      </div>

      ${state.brief ? `<div class="p-2.5 rounded-lg bg-indigo-500/15 border border-indigo-500/30 text-xs text-indigo-200"><strong>Follow-up brief:</strong> ${escapeHtml(state.brief)}</div>` : ""}

      <div class="p-3 rounded-xl bg-slate-800/70 border border-slate-700 space-y-2.5">
        <label class="block text-xs font-medium text-slate-300">Video upload (mock)</label>
        <input id="video-file" type="file" accept="video/*" class="block w-full text-xs text-slate-300 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-medium file:bg-indigo-600 file:text-white hover:file:bg-indigo-500" />
        ${state.videoFileName ? `<div class="text-[11px] text-emerald-400">Selected: ${escapeHtml(state.videoFileName)}</div>` : ""}
        <input id="video-title" type="text" value="${escapeHtml(state.videoTitle)}" placeholder="Video title" class="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white" />
      </div>

      <div class="p-3 rounded-xl bg-slate-800/70 border border-slate-700 space-y-2">
        <label class="block text-xs font-medium text-slate-300">Transcript</label>
        <textarea id="transcript-input" rows="4" class="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white">${escapeHtml(state.transcript)}</textarea>
      </div>

      <div class="flex flex-wrap gap-2">
        ${PLATFORMS.map((p) => {
          const checked = state.selectedPlatforms.includes(p);
          return `<button type="button" data-plat="${p}" class="plat-toggle px-2.5 py-1 rounded-full text-xs border ${
            checked ? "bg-indigo-600 border-indigo-500 text-white" : "bg-slate-800 border-slate-700 text-slate-400"
          }">${p}</button>`;
        }).join("")}
      </div>

      <button id="gen-captions-btn" class="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-medium text-white">
        Generate 3 Captions
      </button>

      <div id="studio-results" class="space-y-3">
        ${renderCaptionVariantsHtml()}
      </div>
    </div>
  `;

  document.getElementById("video-file").addEventListener("change", (e) => {
    const f = e.target.files[0];
    if (f) {
      state.videoFileName = f.name;
      state.videoTitle = f.name.replace(/\.[^/.]+$/, "");
      renderStudio(main);
    }
  });
  document.getElementById("video-title").addEventListener("input", (e) => {
    state.videoTitle = e.target.value;
  });
  document.getElementById("transcript-input").addEventListener("input", (e) => {
    state.transcript = e.target.value;
  });
  document.querySelectorAll(".plat-toggle").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = btn.dataset.plat;
      if (state.selectedPlatforms.includes(p)) {
        state.selectedPlatforms = state.selectedPlatforms.filter((x) => x !== p);
      } else {
        state.selectedPlatforms.push(p);
      }
      renderStudio(main);
    });
  });
  document.getElementById("gen-captions-btn").addEventListener("click", async () => {
    const resEl = document.getElementById("studio-results");
    resEl.innerHTML = `<div class="p-4 rounded-xl bg-slate-800/50 text-xs text-slate-300 animate-pulse">Generating 3 caption variants...</div>`;
    try {
      const resp = await fetch("/api/ai/captions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          transcript: state.transcript,
          platforms: state.selectedPlatforms,
          brief: state.brief,
        }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.error || "Failed to generate captions");
      state.captionVariants = data.variants || [];
      state.captionVariants.forEach((v) => {
        state.captionsByPlatform[v.platform] = `${v.hook}\n\n${v.body}\n\n${v.cta}\n${(v.hashtags || []).join(" ")}`;
      });
      resEl.innerHTML = renderCaptionVariantsHtml();
      bindUseInPublish();
    } catch (err) {
      resEl.innerHTML = `<div class="p-3 rounded-xl bg-rose-500/15 border border-rose-500/30 text-xs text-rose-300">${escapeHtml(err.message)}</div>`;
    }
  });
  bindUseInPublish();
}

function renderCaptionVariantsHtml() {
  if (!state.captionVariants.length) {
    return `<div class="p-4 rounded-xl border border-dashed border-slate-700 text-xs text-slate-400 text-center">No variants yet. Click "Generate 3 Captions" above.</div>`;
  }
  return state.captionVariants
    .map(
      (v, idx) => `
      <div class="p-3 rounded-xl bg-slate-800 border border-slate-700 space-y-2">
        <div class="flex items-center justify-between">
          <span class="text-[11px] uppercase tracking-wider font-semibold text-indigo-400">${escapeHtml(v.platform)} • Variant ${idx + 1}</span>
          <button data-idx="${idx}" class="use-variant-btn text-[11px] px-2 py-1 rounded bg-indigo-600 text-white">Use in Publish</button>
        </div>
        <div class="text-xs font-semibold text-white">${escapeHtml(v.hook)}</div>
        <div class="text-xs text-slate-300 whitespace-pre-line">${escapeHtml(v.body)}</div>
        <div class="text-xs text-emerald-300 font-medium">${escapeHtml(v.cta)}</div>
        <div class="text-[11px] text-sky-300">${escapeHtml((v.hashtags || []).join(" "))}</div>
        <div class="pt-1 border-t border-slate-700/70 text-[11px] text-slate-400">
          <span class="text-slate-500">From transcript:</span> "${escapeHtml(v.source_line)}"
        </div>
      </div>
    `
    )
    .join("");
}

function bindUseInPublish() {
  document.querySelectorAll(".use-variant-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const v = state.captionVariants[Number(btn.dataset.idx)];
      if (v) {
        state.captionsByPlatform[v.platform] = `${v.hook}\n\n${v.body}\n\n${v.cta}\n${(v.hashtags || []).join(" ")}`;
        if (!state.selectedPlatforms.includes(v.platform)) state.selectedPlatforms.push(v.platform);
      }
      setTab("publish");
    });
  });
}

// 2. PUBLISH SHEET
function renderPublish(main) {
  main.innerHTML = `
    <div class="space-y-4">
      <div>
        <h1 class="text-lg font-semibold">Publish Sheet</h1>
        <p class="text-xs text-slate-400">One upload, per-platform checklist, and live status.</p>
      </div>

      <div class="p-3 rounded-xl bg-slate-800/70 border border-slate-700 space-y-1">
        <div class="text-xs font-semibold text-white">${escapeHtml(state.videoTitle || "Untitled Video")}</div>
        <div class="text-[11px] text-slate-400">Aspect 9:16 • 35s • Ready</div>
      </div>

      <div class="space-y-2">
        <div class="text-xs font-medium text-slate-300">Platforms & Captions</div>
        ${PLATFORMS.map((p) => {
          const checked = state.selectedPlatforms.includes(p);
          const cap = state.captionsByPlatform[p] || `${state.videoTitle} — watch till the end! #creator #${p}`;
          return `
            <div class="p-3 rounded-xl bg-slate-800/60 border border-slate-700 space-y-2">
              <label class="flex items-center justify-between text-xs font-medium">
                <span class="capitalize">${p}</span>
                <input type="checkbox" data-pub-plat="${p}" class="pub-plat-cb rounded" ${checked ? "checked" : ""} />
              </label>
              ${
                checked
                  ? `<textarea data-cap-plat="${p}" rows="2" class="pub-cap-input w-full px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white">${escapeHtml(cap)}</textarea>
                     <div class="text-[11px] text-emerald-400">✓ Aspect 9:16 • ✓ Duration 35s • ✓ Privacy: Public</div>`
                  : ""
              }
            </div>
          `;
        }).join("")}
      </div>

      <div class="grid grid-cols-2 gap-2">
        <button id="publish-now-btn" class="py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold text-white">
          Publish Now
        </button>
        <button id="schedule-btn" class="py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-600 text-xs font-semibold text-slate-200">
          Schedule (+1h)
        </button>
      </div>

      <div id="publish-status-list" class="space-y-2">
        ${state.publishStatuses
          .map(
            (s) => `
          <div class="p-2.5 rounded-lg bg-slate-800 border border-slate-700 flex items-center justify-between text-xs">
            <span class="capitalize font-medium">${escapeHtml(s.platform)}</span>
            <span class="px-2 py-0.5 rounded-full text-[11px] ${
              s.status === "published" || s.status === "scheduled"
                ? "bg-emerald-500/20 text-emerald-300"
                : s.status === "needs_action"
                ? "bg-rose-500/20 text-rose-300"
                : "bg-amber-500/20 text-amber-300"
            }">${escapeHtml(s.status)} — ${escapeHtml(s.reason)}</span>
          </div>
        `
          )
          .join("")}
      </div>
    </div>
  `;

  document.querySelectorAll(".pub-plat-cb").forEach((cb) => {
    cb.addEventListener("change", (e) => {
      const p = cb.dataset.pubPlat;
      if (e.target.checked && !state.selectedPlatforms.includes(p)) state.selectedPlatforms.push(p);
      if (!e.target.checked) state.selectedPlatforms = state.selectedPlatforms.filter((x) => x !== p);
      renderPublish(main);
    });
  });
  document.querySelectorAll(".pub-cap-input").forEach((ta) => {
    ta.addEventListener("input", (e) => {
      state.captionsByPlatform[ta.dataset.capPlat] = e.target.value;
    });
  });

  async function doPublish(scheduledFor = "") {
    const stages = ["queued", "uploading", "processing"];
    for (const st of stages) {
      state.publishStatuses = state.selectedPlatforms.map((p) => ({
        platform: p,
        status: st,
        reason: st === "queued" ? "Waiting in queue" : st === "uploading" ? "Uploading video" : "Processing",
      }));
      renderPublish(main);
      await new Promise((r) => setTimeout(r, 350));
    }

    const resp = await fetch("/api/publish", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: state.videoTitle,
        transcript: state.transcript,
        platforms: state.selectedPlatforms,
        captions: state.captionsByPlatform,
        scheduled_for: scheduledFor,
      }),
    });
    const data = await resp.json();
    state.publishStatuses = data.variants || [];
    state.activePostId = data.post_id;
    renderPublish(main);
  }

  document.getElementById("publish-now-btn").addEventListener("click", () => doPublish(""));
  document.getElementById("schedule-btn").addEventListener("click", () => doPublish(new Date(Date.now() + 3600000).toISOString()));
}

// 3. LIVE PULSE
async function renderPulse(main) {
  if (!state.activePostId) {
    // Load latest post from dashboard
    const resp = await fetch("/api/posts");
    const data = await resp.json();
    if (data.posts && data.posts.length) {
      state.activePostId = data.posts[0].id;
    }
  }

  if (!state.activePostId) {
    main.innerHTML = `<div class="p-4 rounded-xl bg-slate-800 text-xs text-slate-400">No posts yet. Publish a video first.</div>`;
    return;
  }

  main.innerHTML = `
    <div class="space-y-4">
      <div class="flex items-center justify-between">
        <div>
          <h1 class="text-lg font-semibold">Live Pulse</h1>
          <p class="text-xs text-slate-400">Auto-refreshes every 4s • First 24h</p>
        </div>
        <span id="pulse-counter" class="text-[11px] px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300">Live</span>
      </div>
      <div id="pulse-body" class="text-xs text-slate-400">Loading live metrics...</div>
    </div>
  `;

  async function fetchPulse() {
    try {
      const resp = await fetch(`/api/pulse/${state.activePostId}`);
      const d = await resp.json();
      state.pulseUpdatesCount += 1;
      const counterEl = document.getElementById("pulse-counter");
      if (counterEl) counterEl.textContent = `Live (${state.pulseUpdatesCount} updates)`;
      const bodyEl = document.getElementById("pulse-body");
      if (!bodyEl) return;

      const pacePct = Math.min(100, Math.round((d.total_views / Math.max(1, d.median_1h_views)) * 100));
      bodyEl.innerHTML = `
        <div class="space-y-3">
          <div class="p-3 rounded-xl bg-slate-800 border border-slate-700 space-y-2">
            <div class="text-xs font-semibold text-white">${escapeHtml(d.title)}</div>
            <div class="text-2xl font-bold text-indigo-400">${d.total_views.toLocaleString()} <span class="text-xs font-normal text-slate-400">views</span></div>
            <div class="text-[11px] text-slate-300">Your median at 1 h is <strong>${d.median_1h_views}</strong> views (${pacePct}% of pace)</div>
            <div class="w-full h-2 rounded-full bg-slate-900 overflow-hidden">
              <div class="h-full bg-indigo-500 transition-all" style="width: ${pacePct}%"></div>
            </div>
          </div>

          ${(d.platforms || [])
            .map(
              (p) => `
            <div class="p-3 rounded-xl bg-slate-800/60 border border-slate-700 space-y-1.5">
              <div class="flex justify-between text-xs font-semibold capitalize text-white">
                <span>${p.platform}</span>
                <span>${p.views.toLocaleString()} views</span>
              </div>
              <div class="grid grid-cols-3 gap-2 text-[11px] text-slate-300">
                <div>Watch: ${Math.round(p.watch_time_sec)}s</div>
                <div>Likes: ${p.likes}</div>
                <div>Comments: ${p.comments}</div>
                <div>Saves: ${p.saves}</div>
                <div>Shares: ${p.shares}</div>
                <div>Follows: +${p.followers_gained}</div>
              </div>
            </div>
          `
            )
            .join("")}
        </div>
      `;
    } catch (err) {
      const bodyEl = document.getElementById("pulse-body");
      if (bodyEl) bodyEl.innerHTML = `<div class="text-rose-400 text-xs">Error loading pulse.</div>`;
    }
  }

  await fetchPulse();
  if (state.pulseTimer) clearInterval(state.pulseTimer);
  state.pulseTimer = setInterval(fetchPulse, 4000);
}

// 4. DASHBOARD
async function renderDashboard(main) {
  main.innerHTML = `<div class="text-xs text-slate-400">Loading dashboard...</div>`;
  try {
    const resp = await fetch("/api/posts");
    state.dashboardData = await resp.json();
    drawDashboard(main);
  } catch (err) {
    main.innerHTML = `<div class="p-3 rounded-xl bg-rose-500/15 text-xs text-rose-300">Failed to load dashboard.</div>`;
  }
}

function drawDashboard(main) {
  const d = state.dashboardData;
  if (!d || !d.posts.length) {
    main.innerHTML = `<div class="p-4 rounded-xl bg-slate-800 text-xs text-slate-400">No posts yet.</div>`;
    return;
  }

  const sorted = [...d.posts].sort((a, b) => {
    const mul = state.sortDir === "desc" ? -1 : 1;
    return (a[state.sortBy] - b[state.sortBy]) * mul;
  });

  // Simple SVG trend bar chart of last 10 posts
  const recent = [...d.posts].slice(0, 10).reverse();
  const maxV = Math.max(...recent.map((p) => p.views), 1);
  const bars = recent
    .map((p, i) => {
      const h = Math.max(4, Math.round((p.views / maxV) * 48));
      return `<rect x="${i * 32 + 4}" y="${52 - h}" width="22" height="${h}" rx="3" fill="#6366f1" />`;
    })
    .join("");

  main.innerHTML = `
    <div class="space-y-4">
      <h1 class="text-lg font-semibold">Dashboard</h1>

      <div class="grid grid-cols-3 gap-2">
        <div class="p-2.5 rounded-xl bg-slate-800 border border-slate-700">
          <div class="text-[11px] text-slate-400">Total Views</div>
          <div class="text-sm font-bold text-white">${d.totals.views.toLocaleString()}</div>
        </div>
        <div class="p-2.5 rounded-xl bg-slate-800 border border-slate-700">
          <div class="text-[11px] text-slate-400">Total Likes</div>
          <div class="text-sm font-bold text-white">${d.totals.likes.toLocaleString()}</div>
        </div>
        <div class="p-2.5 rounded-xl bg-slate-800 border border-slate-700">
          <div class="text-[11px] text-slate-400">Posts</div>
          <div class="text-sm font-bold text-white">${d.totals.posts_count}</div>
        </div>
      </div>

      <div class="p-3 rounded-xl bg-slate-800/70 border border-slate-700">
        <div class="text-[11px] text-slate-400 mb-2">Recent 10 Posts Trend</div>
        <svg viewBox="0 0 324 56" class="w-full h-14">${bars}</svg>
      </div>

      <div class="flex gap-1.5 text-[11px]">
        <span class="text-slate-400 py-1">Sort:</span>
        ${["views", "engagement_rate", "watch_through"]
          .map(
            (k) => `<button data-sort="${k}" class="sort-btn px-2 py-1 rounded ${
              state.sortBy === k ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-300"
            }">${k.replace("_", " ")}</button>`
          )
          .join("")}
      </div>

      <div class="space-y-2">
        ${sorted
          .map(
            (p) => `
          <div data-post-id="${p.id}" class="post-row p-3 rounded-xl bg-slate-800/70 border border-slate-700 hover:border-indigo-500 cursor-pointer space-y-1">
            <div class="text-xs font-semibold text-white truncate">${escapeHtml(p.title)}</div>
            <div class="flex justify-between text-[11px] text-slate-300">
              <span>${p.views.toLocaleString()} views</span>
              <span>${p.engagement_rate}% eng</span>
              <span>${p.watch_through}% watch</span>
            </div>
          </div>
        `
          )
          .join("")}
      </div>

      <div id="post-detail-box"></div>
    </div>
  `;

  document.querySelectorAll(".sort-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const k = btn.dataset.sort;
      if (state.sortBy === k) state.sortDir = state.sortDir === "desc" ? "asc" : "desc";
      else {
        state.sortBy = k;
        state.sortDir = "desc";
      }
      drawDashboard(main);
    });
  });

  document.querySelectorAll(".post-row").forEach((row) => {
    row.addEventListener("click", async () => {
      const resp = await fetch(`/api/posts/${row.dataset.postId}`);
      const detail = await resp.json();
      const box = document.getElementById("post-detail-box");
      box.innerHTML = `
        <div class="p-3 rounded-xl bg-slate-800 border border-indigo-500/50 space-y-2">
          <div class="text-xs font-semibold text-indigo-300">Post Detail: ${escapeHtml(detail.post.title)}</div>
          <div class="text-[11px] text-slate-300">Timeline: ${(detail.timeline || [])
            .map((t) => `${t.minutes_since_publish}m: ${t.views}`)
            .join(" → ")}</div>
          <div class="text-[11px] text-emerald-300">Retention: ${(detail.retention_curve || [])
            .map((r) => `${r.sec}s (${r.pct}%)`)
            .join(" → ")}</div>
        </div>
      `;
      box.scrollIntoView({ behavior: "smooth" });
    });
  });
}

// 5. COACH
async function renderCoach(main) {
  main.innerHTML = `<div class="text-xs text-slate-400">Loading Coach...</div>`;
  try {
    const resp = await fetch("/api/coach");
    const data = await resp.json();
    state.coachData = data;

    if (!data.sample_ok) {
      main.innerHTML = `<div class="p-4 rounded-xl bg-amber-500/15 border border-amber-500/30 text-xs text-amber-200">Sample is too small (${data.comparable_posts} comparable posts; need at least 8) to give advice.</div>`;
      return;
    }

    main.innerHTML = `
      <div class="space-y-4">
        <div>
          <h1 class="text-lg font-semibold">Coach</h1>
          <p class="text-xs text-slate-400">Evidence-backed suggestions from your ${data.comparable_posts} posts.</p>
        </div>
        <div class="space-y-3">
          ${data.recommendations
            .map(
              (r, i) => `
            <div class="p-3 rounded-xl bg-slate-800 border border-slate-700 space-y-2">
              <div class="flex justify-between items-center">
                <span class="text-[11px] font-semibold text-indigo-400">#${i + 1} • ${escapeHtml(r.impact.toUpperCase())} IMPACT</span>
                <span class="text-[11px] text-slate-400 truncate max-w-[180px]">${escapeHtml(r.title)}</span>
              </div>
              <div class="text-xs font-medium text-white">${escapeHtml(r.text)}</div>
              <div class="text-[11px] text-slate-300 bg-slate-900/80 p-2 rounded-lg border border-slate-700/60">
                <strong>Evidence:</strong> ${escapeHtml(r.evidence)}
              </div>
              <button data-brief="${escapeHtml(r.follow_up_brief)}" class="follow-up-btn w-full py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white">
                Create the follow-up
              </button>
            </div>
          `
            )
            .join("")}
        </div>
      </div>
    `;

    document.querySelectorAll(".follow-up-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.brief = btn.dataset.brief;
        setTab("studio");
      });
    });
  } catch (err) {
    main.innerHTML = `<div class="p-3 rounded-xl bg-rose-500/15 text-xs text-rose-300">Failed to load Coach.</div>`;
  }
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

render();
