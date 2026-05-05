/* ============================================================
   MediaFlow — main.js
   Complete frontend logic for the Media-to-Markdown pipeline UI
   ============================================================ */

'use strict';

// ─────────────────────────────────────────────────────────────
// CONFIGURATION
// ─────────────────────────────────────────────────────────────
const API_BASE        = '/api';
const POLL_INTERVAL   = 2000;
const TOAST_DURATION  = 4000;
const MAX_FILE_SIZE   = 500 * 1024 * 1024;

// ─────────────────────────────────────────────────────────────
// GLOBAL STATE
// ─────────────────────────────────────────────────────────────
const state = {
  jobs:          {},   // keyed by job_id
  pollTimer:     null,
  modalJobId:    null,
  modalFilename: null,
  currentMode:   'upload',
};

// ─────────────────────────────────────────────────────────────
// UTILITY FUNCTIONS
// ─────────────────────────────────────────────────────────────
function formatBytes(bytes) {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}

function truncateFilename(name, maxLength = 40) {
  if (!name) return '';
  if (name.length <= maxLength) return name;
  const ext = name.lastIndexOf('.') > 0 ? name.slice(name.lastIndexOf('.')) : '';
  const base = name.slice(0, maxLength - ext.length - 3);
  return `${base}…${ext}`;
}

function getFileIcon(filetype) {
  const map = {
    'pdf document': '📄', 'audio file': '🎵', 'video file': '🎬',
    'image file': '🖼️', 'powerpoint': '📊', 'google drive': '☁️',
    'web page': '🌐', 'web': '🌐', 'drive': '☁️',
  };
  return map[(filetype || '').toLowerCase()] || '📁';
}

function getTypeClass(filetype) {
  const key = (filetype || '').toLowerCase();
  if (key.includes('pdf'))        return 'pdf';
  if (key.includes('audio'))      return 'audio';
  if (key.includes('video'))      return 'video';
  if (key.includes('image'))      return 'image';
  if (key.includes('powerpoint')) return 'pptx';
  if (key.includes('drive'))      return 'drive';
  if (key.includes('web'))        return 'web';
  return 'default';
}

async function copyToClipboard(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.cssText = 'position:fixed;opacity:0';
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(ta);
    return ok;
  }
}

function animateCounter(el, target) {
  if (!el) return;
  const current = parseInt(el.textContent, 10) || 0;
  if (current === target) return;
  const diff = target - current;
  const steps = Math.min(Math.abs(diff), 20);
  const step = diff / steps;
  let count = current, i = 0;
  const tick = () => {
    i++; count += step;
    el.textContent = Math.round(i < steps ? count : target);
    if (i < steps) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

// ─────────────────────────────────────────────────────────────
// RIPPLE EFFECT
// ─────────────────────────────────────────────────────────────
function addRipple(btn, event) {
  const rect = btn.getBoundingClientRect();
  const size = Math.max(rect.width, rect.height);
  const ripple = document.createElement('span');
  ripple.className = 'ripple-effect';
  ripple.style.cssText = `width:${size}px;height:${size}px;left:${event.clientX - rect.left - size/2}px;top:${event.clientY - rect.top - size/2}px`;
  btn.appendChild(ripple);
  ripple.addEventListener('animationend', () => ripple.remove());
}
document.addEventListener('click', (e) => { const btn = e.target.closest('.btn'); if (btn) addRipple(btn, e); });

// ─────────────────────────────────────────────────────────────
// TOAST NOTIFIER
// ─────────────────────────────────────────────────────────────
const ToastNotifier = (() => {
  const container = document.getElementById('toast-container');
  const icons = { success: '✅', error: '❌', info: 'ℹ️', warning: '⚠️' };

  function show(message, type = 'info', duration = TOAST_DURATION) {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `<span class="toast-icon">${icons[type]||'ℹ️'}</span><span class="toast-text">${message}</span><span class="toast-close">✕</span>`;
    toast.addEventListener('click', () => dismiss(toast));
    container.appendChild(toast);
    toast._timer = setTimeout(() => dismiss(toast), duration);
    return toast;
  }

  function dismiss(toast) {
    if (toast._dismissed) return;
    toast._dismissed = true;
    clearTimeout(toast._timer);
    toast.classList.add('dismissing');
    toast.addEventListener('animationend', () => toast.remove(), { once: true });
    setTimeout(() => { if (toast.parentNode) toast.remove(); }, 400);
  }

  return { show, dismiss };
})();

function showToast(message, type = 'info') { ToastNotifier.show(message, type); }

// ─────────────────────────────────────────────────────────────
// CONFETTI CANNON
// ─────────────────────────────────────────────────────────────
const ConfettiCannon = (() => {
  const canvas = document.getElementById('confetti-canvas');
  const ctx = canvas.getContext('2d');
  let particles = [], animId = null;
  const colors = ['#8B5CF6','#06B6D4','#10B981','#F59E0B','#F43F5E','#A78BFA','#34D399','#FCD34D'];

  function resize() { canvas.width = window.innerWidth; canvas.height = window.innerHeight; }
  window.addEventListener('resize', resize);
  resize();

  function createParticle(x, y) {
    return { x, y, vx:(Math.random()-.5)*12, vy:(Math.random()-.8)*14,
      color:colors[Math.floor(Math.random()*colors.length)],
      size:Math.random()*8+4, rotation:Math.random()*360,
      rotationSpeed:(Math.random()-.5)*8, gravity:.4, opacity:1,
      shape:Math.random()>.5?'rect':'circle' };
  }

  function fire(x, y, count=80) {
    for (let i=0;i<count;i++) particles.push(createParticle(x,y));
    if (!animId) animate();
  }

  function animate() {
    ctx.clearRect(0,0,canvas.width,canvas.height);
    particles = particles.filter(p=>p.opacity>0.01);
    for (const p of particles) {
      p.x+=p.vx; p.y+=p.vy; p.vy+=p.gravity; p.vx*=.99;
      p.rotation+=p.rotationSpeed; p.opacity-=.012;
      ctx.save(); ctx.globalAlpha=Math.max(0,p.opacity);
      ctx.translate(p.x,p.y); ctx.rotate(p.rotation*Math.PI/180);
      ctx.fillStyle=p.color;
      if (p.shape==='rect') ctx.fillRect(-p.size/2,-p.size/4,p.size,p.size/2);
      else { ctx.beginPath(); ctx.arc(0,0,p.size/2,0,Math.PI*2); ctx.fill(); }
      ctx.restore();
    }
    if (particles.length>0) animId=requestAnimationFrame(animate);
    else { animId=null; ctx.clearRect(0,0,canvas.width,canvas.height); }
  }

  function burst() {
    const cx=window.innerWidth/2, cy=window.innerHeight/3;
    fire(cx,cy,120);
    setTimeout(()=>fire(cx-200,cy+50,60),150);
    setTimeout(()=>fire(cx+200,cy+50,60),300);
  }

  return { burst, fire };
})();

// ─────────────────────────────────────────────────────────────
// STATS COUNTER
// ─────────────────────────────────────────────────────────────
const StatsCounter = (() => {
  const elTotal  = document.getElementById('stat-total');
  const elActive = document.getElementById('stat-active');
  const elDone   = document.getElementById('stat-done');

  function update(jobs) {
    const values = Object.values(jobs);
    animateCounter(elTotal,  values.length);
    animateCounter(elActive, values.filter(j=>j.status==='processing'||j.status==='queued').length);
    animateCounter(elDone,   values.filter(j=>j.status==='done').length);
  }
  return { update };
})();

// ─────────────────────────────────────────────────────────────
// MODE SWITCHER
// ─────────────────────────────────────────────────────────────
function switchMode(mode) {
  state.currentMode = mode;
  ['upload','drive'].forEach(m => {
    document.getElementById(`tab-${m}`).classList.toggle('active', m===mode);
    document.getElementById(`tab-${m}`).setAttribute('aria-selected', m===mode);
    document.getElementById(`panel-${m}`).classList.toggle('active', m===mode);
  });
  if (mode==='drive') setTimeout(()=>document.getElementById('drive-url-input').focus(), 100);
}

// ─────────────────────────────────────────────────────────────
// FILE UPLOADER
// ─────────────────────────────────────────────────────────────
const FileUploader = (() => {
  const zone      = document.getElementById('upload-zone');
  const fileInput = document.getElementById('file-input');
  const icon      = document.getElementById('upload-icon');
  const title     = document.getElementById('upload-zone-title');

  const SUPPORTED = new Set([
    '.pdf','.mp3','.wav','.m4a','.ogg',
    '.mp4','.mov','.avi','.mkv',
    '.png','.jpg','.jpeg','.tiff','.bmp',
    '.ppt','.pptx',
  ]);

  zone.addEventListener('dragenter', (e) => { e.preventDefault(); zone.classList.add('drag-over'); icon.textContent='📥'; title.innerHTML='Release to upload <span class="gradient-text">your file</span>'; });
  zone.addEventListener('dragover',  (e) => { e.preventDefault(); e.dataTransfer.dropEffect='copy'; });
  zone.addEventListener('dragleave', (e) => { if (!zone.contains(e.relatedTarget)) { zone.classList.remove('drag-over'); icon.textContent='📂'; title.innerHTML='Drop your file here, or <span class="gradient-text">browse</span>'; } });
  zone.addEventListener('drop', (e) => { e.preventDefault(); zone.classList.remove('drag-over'); icon.textContent='📂'; title.innerHTML='Drop your file here, or <span class="gradient-text">browse</span>'; if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]); });
  fileInput.addEventListener('change', () => { if (fileInput.files[0]) handleFile(fileInput.files[0]); fileInput.value=''; });

  function handleFile(file) {
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    if (!SUPPORTED.has(ext)) { ToastNotifier.show(`Unsupported file type: <strong>${ext}</strong>`, 'error'); return; }
    if (file.size > MAX_FILE_SIZE) { ToastNotifier.show(`File too large: <strong>${formatBytes(file.size)}</strong> (max 500 MB)`, 'error'); return; }
    upload(file, ext);
  }

  async function upload(file, ext) {
    const formData = new FormData();
    formData.append('file', file);
    icon.textContent = '⏳';
    title.innerHTML = `Uploading <strong>${truncateFilename(file.name, 30)}</strong>…`;
    zone.style.pointerEvents = 'none';
    try {
      const res  = await fetch(`${API_BASE}/upload`, { method:'POST', body:formData });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || `Upload failed (${res.status})`);
      ToastNotifier.show(`✅ <strong>${truncateFilename(file.name,25)}</strong> queued for conversion`, 'success');
      JobTracker.addJob(data.job_id, { filename: file.name, filetype: ext });
    } catch (err) {
      ToastNotifier.show(`Upload failed: ${err.message}`, 'error');
    } finally {
      icon.textContent='📂';
      title.innerHTML='Drop your file here, or <span class="gradient-text">browse</span>';
      zone.style.pointerEvents='';
    }
  }

  return { handleFile };
})();

// ─────────────────────────────────────────────────────────────
// LINK PANEL
// ─────────────────────────────────────────────────────────────
function detectUrlType(val) {
  const badge = document.getElementById('url-type-badge');
  const btn   = document.getElementById('submit-btn-label');
  const icon  = document.getElementById('link-panel-icon');
  if (!badge || !btn) return;
  const isDrive = val.includes('drive.google.com') || val.includes('docs.google.com');
  const isWeb   = !isDrive && (val.startsWith('http://') || val.startsWith('https://'));
  if (isDrive) {
    badge.innerHTML = '<span style="font-size:0.8rem;padding:2px 10px;border-radius:999px;background:rgba(66,133,244,0.15);color:#4285f4;">☁️ Google Drive detected</span>';
    btn.innerHTML   = '☁️ &nbsp;Convert from Drive';
    if (icon) icon.innerHTML = '☁️';
  } else if (isWeb) {
    badge.innerHTML = '<span style="font-size:0.8rem;padding:2px 10px;border-radius:999px;background:rgba(52,168,83,0.15);color:#34a853;">🌐 Web URL detected</span>';
    btn.innerHTML   = '🌐 &nbsp;Convert Web Page';
    if (icon) icon.innerHTML = '🌐';
  } else {
    badge.innerHTML = '';
    btn.innerHTML   = '🔗 &nbsp;Convert Link';
    if (icon) icon.innerHTML = '🔗';
  }
}

async function pasteFromClipboard() {
  const input = document.getElementById('drive-url-input');
  try {
    const text = await navigator.clipboard.readText();
    input.value = text.trim();
    input.focus();
    detectUrlType(input.value);
    const label = document.getElementById('paste-label');
    if (label) { label.textContent='Pasted!'; setTimeout(()=>{label.textContent='Paste';}, 2000); }
  } catch {
    ToastNotifier.show('Could not read clipboard. Please paste manually.', 'warning');
  }
}

async function submitDriveUrl() {
  const input = document.getElementById('drive-url-input');
  const btn   = document.getElementById('btn-drive-submit');
  const url   = input.value.trim();

  if (!url) { ToastNotifier.show('Please enter a URL first', 'warning'); input.focus(); return; }

  const isDrive = url.includes('drive.google.com') || url.includes('docs.google.com');
  const isWeb   = url.startsWith('http://') || url.startsWith('https://');

  if (!isDrive && !isWeb) { ToastNotifier.show('Please enter a valid http:// or https:// URL', 'error'); input.focus(); return; }

  btn.classList.add('loading');
  btn.disabled = true;

  try {
    const res  = await fetch(`${API_BASE}/drive`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, url_type: isDrive ? 'drive' : 'web' }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
    ToastNotifier.show(`${isDrive?'☁️ Google Drive':'🌐 Web page'} queued for conversion`, 'success');
    input.value = '';
    detectUrlType('');
    JobTracker.addJob(data.job_id, {
  filename: isDrive ? 'Google Drive' : url,
  filetype: isDrive ? 'Google Drive' : 'Web Page'
});
  } catch (err) {
    ToastNotifier.show(`Error: ${err.message}`, 'error');
  } finally {
    btn.classList.remove('loading');
    btn.disabled = false;
  }
}

function submitLinkUrl() { submitDriveUrl(); }

// ─────────────────────────────────────────────────────────────
// JOB CARD RENDERER
// ─────────────────────────────────────────────────────────────
function renderJobCard(jobId, job) {
  const typeClass = getTypeClass(job.filetype);
  const icon      = getFileIcon(job.filetype);
  const isDone    = job.status === 'done';
  const isError   = job.status === 'error';
  const pct       = job.progress || 0;

  const displayName = truncateFilename(job.filename || '', 45);
  const time = job.created_at || '';

  const card = document.createElement('div');
  card.className = `glass-card job-card status-${job.status}`;
  card.id        = `job-${jobId}`;
  card.setAttribute('role', 'listitem');

  card.innerHTML = `
    <div class="job-card-inner">
      <div class="job-file-icon job-icon-${typeClass}" aria-hidden="true">${icon}</div>
      <div class="job-body">
        <div class="job-top-row">
          <span class="job-filename" title="${job.filename||''}">${displayName}</span>
          <span class="job-type-badge type-${typeClass}">${job.filetype || ''}</span>
          <span class="job-status-badge status-${job.status}" id="badge-${jobId}">${job.status}</span>
          <span class="job-time">${time}</span>
        </div>

        <div class="progress-wrap">
          <div class="progress-track" role="progressbar" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100">
            <div class="progress-fill ${isDone?'done':isError?'error':''}" id="fill-${jobId}" style="width:${pct}%"></div>
          </div>
          <div class="progress-meta">
            <span class="progress-message" id="msg-${jobId}">${job.message || ''}</span>
            <span class="progress-pct" id="pct-${jobId}">${pct}%</span>
          </div>
        </div>

        <div class="job-actions" id="actions-${jobId}" style="display:${isDone?'flex':'none'}">
          <button class="btn btn-success" onclick="downloadFile('${jobId}')" aria-label="Download markdown file">
            ⬇️ &nbsp;Download
          </button>
          <button class="btn btn-primary" onclick="previewFile('${jobId}')" aria-label="Preview markdown content">
            👁️ &nbsp;Preview
          </button>
        </div>

        <div class="job-stats-row" id="stats-${jobId}" style="display:${isDone?'flex':'none'}">
          <span class="job-stat-item">
            <span class="stat-icon">📝</span>
            <span id="words-${jobId}">${(job.word_count||0).toLocaleString()} words</span>
          </span>
          <span class="job-stat-item">
            <span class="stat-icon">🔤</span>
            <span id="chars-${jobId}">${(job.char_count||0).toLocaleString()} chars</span>
          </span>
        </div>

        <div class="job-error-msg" id="err-${jobId}">${isError ? (job.message||'An error occurred.') : ''}</div>
      </div>
    </div>
  `;

  return card;
}

// ─────────────────────────────────────────────────────────────
// JOB TRACKER
// ─────────────────────────────────────────────────────────────
const JobTracker = (() => {
  let jobsList, emptyState, jobsCount;
  let pollingActive = false;

  function initElements() {
    jobsList   = document.getElementById('jobs-list');
    emptyState = document.getElementById('empty-state');
    jobsCount  = document.getElementById('jobs-count');
  }

function addJob(jobId, meta = {}) {
  initElements();
  console.log('addJob called:', jobId, meta, 'jobsList:', jobsList);
  const placeholderJob = {
    status: 'processing',
    progress: 0,
    message: 'Starting...',
    filename: meta.filename || 'Processing...',
    filetype: meta.filetype || 'Processing',
    word_count: 0,
    char_count: 0,
    created_at: new Date().toLocaleTimeString(),
  };
  state.jobs[jobId] = placeholderJob;
  const card = renderJobCard(jobId, placeholderJob);
  jobsList.prepend(card);
  updateUI();
  card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  startPolling();
}

  function startPolling() {
    if (pollingActive) return;
    pollingActive = true;
    poll();
  }

  function stopPolling() {
    pollingActive = false;
    if (state.pollTimer) { clearTimeout(state.pollTimer); state.pollTimer = null; }
  }

async function poll() {
    if (!pollingActive) return;
    const activeJobIds = Object.entries(state.jobs)
      .filter(([, j]) => j.status === 'queued' || j.status === 'processing')
      .map(([id]) => id);
    console.log('Polling active jobs:', activeJobIds); // ← add this
    if (activeJobIds.length === 0) { stopPolling(); return; }
    await Promise.all(activeJobIds.map(id => refreshJob(id)));
    state.pollTimer = setTimeout(poll, POLL_INTERVAL);
  }

  // ✅ Fixed: uses /api/status/{jobId} which matches Flask route
  async function fetchJob(jobId) {
    try {
      const res = await fetch(`${API_BASE}/status/${jobId}`);
      if (!res.ok) return null;
      return await res.json();
    } catch { return null; }
  }

  async function refreshJob(jobId) {
    const job = await fetchJob(jobId);
    if (!job) return;
    const prev = state.jobs[jobId];
    state.jobs[jobId] = job;
    updateJobCard(jobId, job, prev);
    updateUI();
  }

  function updateJobCard(jobId, job, prev) {
    const card = document.getElementById(`job-${jobId}`);
    if (!card) return;

    const isDone  = job.status === 'done';
    const isError = job.status === 'error';

    card.className = `glass-card job-card status-${job.status}`;

    const badge = document.getElementById(`badge-${jobId}`);
    if (badge) { badge.className=`job-status-badge status-${job.status}`; badge.textContent=job.status; }

    const fill = document.getElementById(`fill-${jobId}`);
    if (fill) {
      fill.style.width = `${job.progress}%`;
      fill.className   = `progress-fill${isDone?' done':isError?' error':''}`;
      fill.parentElement?.setAttribute('aria-valuenow', job.progress);
    }

    const msg = document.getElementById(`msg-${jobId}`);
    if (msg) msg.textContent = job.message || '';

    const pct = document.getElementById(`pct-${jobId}`);
    if (pct) pct.textContent = `${job.progress}%`;

    const actions = document.getElementById(`actions-${jobId}`);
    const stats   = document.getElementById(`stats-${jobId}`);
    if (actions) actions.style.display = isDone ? 'flex' : 'none';
    if (stats)   stats.style.display   = isDone ? 'flex' : 'none';

    if (isDone) {
      const wordsEl = document.getElementById(`words-${jobId}`);
      const charsEl = document.getElementById(`chars-${jobId}`);
      if (wordsEl) wordsEl.textContent = `${(job.word_count||0).toLocaleString()} words`;
      if (charsEl) charsEl.textContent = `${(job.char_count||0).toLocaleString()} chars`;
    }

    if (isDone && prev?.status !== 'done') onJobComplete(job);

    const errEl = document.getElementById(`err-${jobId}`);
    if (errEl) errEl.textContent = isError ? (job.message||'An error occurred.') : '';
  }

  function onJobComplete(job) {
    ToastNotifier.show(`🎉 <strong>${truncateFilename(job.filename||'', 25)}</strong> converted successfully!`, 'success');
    ConfettiCannon.burst();
  }

  function updateUI() {
    initElements(); 
    const count = Object.keys(state.jobs).length;
    emptyState.style.display = count === 0 ? '' : 'none';
    jobsCount.textContent    = `${count} job${count!==1?'s':''}`;
    StatsCounter.update(state.jobs);
  }

  // ✅ Fixed: /api/jobs returns a dict, convert to entries
  async function loadAll() {
    initElements();
    try {
      const res  = await fetch(`${API_BASE}/jobs`);
      if (!res.ok) { updateUI(); return; }
      const data = await res.json();

      // Backend returns array of job objects
      const jobsArray = Array.isArray(data) ? data : Object.values(data);
      if (!jobsArray.length) { updateUI(); return; }

      // We don't have job_ids from this endpoint — skip for now
      // Jobs will be tracked as they are submitted
      updateUI();
    } catch (err) {
      console.warn('Could not load existing jobs:', err.message);
      updateUI();
    }
  }

  async function clearHistory() {
    const doneIds = Object.entries(state.jobs)
      .filter(([, j]) => j.status === 'done' || j.status === 'error')
      .map(([id]) => id);

    if (doneIds.length === 0) { ToastNotifier.show('No completed jobs to clear', 'info'); return; }
    if (!confirm(`Clear ${doneIds.length} completed job(s) from history?`)) return;

    for (const jobId of doneIds) {
      delete state.jobs[jobId];
      const card = document.getElementById(`job-${jobId}`);
      if (card) {
        card.style.opacity = '0';
        card.style.transform = 'translateX(40px)';
        card.style.transition = 'all 0.3s';
        setTimeout(() => card.remove(), 300);
      }
    }
    setTimeout(updateUI, 350);
    ToastNotifier.show(`🗑️ Cleared ${doneIds.length} job(s) from history`, 'success');
  }

  return { addJob, startPolling, loadAll, clearHistory };
})();

// ─────────────────────────────────────────────────────────────
// DOWNLOAD
// ─────────────────────────────────────────────────────────────
async function downloadFile(jobId) {
  const job = state.jobs[jobId];
  if (!job?.output_file) { ToastNotifier.show('Output file not available yet', 'warning'); return; }

  const filename = job.output_file;
  const url = `${API_BASE}/download/${encodeURIComponent(filename)}`;

  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Server returned ${res.status}`);
    const blob = await res.blob();
    const a    = document.createElement('a');
    a.href     = URL.createObjectURL(blob);
    a.download = filename.split('/').pop();
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(a.href);
    ToastNotifier.show(`⬇️ Downloading <strong>${a.download}</strong>`, 'success');
  } catch (err) {
    ToastNotifier.show(`Download failed: ${err.message}`, 'error');
  }
}

// ─────────────────────────────────────────────────────────────
// PREVIEW MODAL
// ─────────────────────────────────────────────────────────────
const PreviewModal = (() => {
  const overlay   = document.getElementById('preview-modal');
  const titleEl   = document.getElementById('modal-title');
  const contentEl = document.getElementById('modal-content');
  const wordsEl   = document.getElementById('modal-words');
  const charsEl   = document.getElementById('modal-chars');
  const linesEl   = document.getElementById('modal-lines');

  function open(jobId) {
    const job = state.jobs[jobId];
    if (!job) return;
    state.modalJobId    = jobId;
    state.modalFilename = job.output_file;
    titleEl.textContent = truncateFilename(job.filename || '', 50);
    const preview = job.preview || '(No preview available)';
    contentEl.textContent = preview;
    const words = preview.trim() ? preview.trim().split(/\s+/).length : 0;
    wordsEl.textContent = `📝 ${words.toLocaleString()} words`;
    charsEl.textContent = `🔤 ${preview.length.toLocaleString()} characters`;
    linesEl.textContent = `📏 ${preview.split('\n').length.toLocaleString()} lines`;
    overlay.classList.add('open');
    overlay.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
    setTimeout(() => contentEl.focus(), 100);
  }

  function close() {
    overlay.classList.remove('open');
    overlay.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    state.modalJobId = state.modalFilename = null;
  }

  return { open, close };
})();

function previewFile(jobId)         { PreviewModal.open(jobId); }
function closeModal()               { PreviewModal.close(); }
function handleModalOverlayClick(e) { if (e.target===document.getElementById('preview-modal')) PreviewModal.close(); }

async function copyModalContent() {
  const content  = document.getElementById('modal-content').textContent;
  const copyIcon = document.getElementById('copy-icon');
  const ok = await copyToClipboard(content);
  copyIcon.textContent = ok ? '✅' : '📋';
  if (ok) ToastNotifier.show('Markdown copied to clipboard!', 'success');
  else    ToastNotifier.show('Could not copy to clipboard', 'error');
  setTimeout(() => { copyIcon.textContent = '📋'; }, 2000);
}

async function downloadFromModal() { if (state.modalJobId) await downloadFile(state.modalJobId); }

document.addEventListener('keydown', (e) => {
  if (e.key==='Escape' && document.getElementById('preview-modal').classList.contains('open')) PreviewModal.close();
});

// ─────────────────────────────────────────────────────────────
// HEALTH CHECK
// ─────────────────────────────────────────────────────────────
async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/health`, { signal: AbortSignal.timeout(3000) });
    if (!res.ok) throw new Error();
  } catch {
    ToastNotifier.show('⚠️ Cannot reach backend. Make sure the server is running.', 'warning', 8000);
  }
}

// ─────────────────────────────────────────────────────────────
// INITIALISE
// ─────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  checkHealth();
  JobTracker.loadAll();

  document.addEventListener('dragover', (e) => e.preventDefault());
  document.addEventListener('drop',     (e) => e.preventDefault());

  const urlInput = document.getElementById('drive-url-input');
  if (urlInput) {
    urlInput.addEventListener('paste', () => { setTimeout(() => { urlInput.value=urlInput.value.trim(); detectUrlType(urlInput.value); }, 0); });
    urlInput.addEventListener('keydown', (e) => { if (e.key==='Enter') submitDriveUrl(); });
  }

  console.log('%c⚡ MediaFlow UI loaded', 'color:#8B5CF6;font-weight:700;font-size:14px');
  console.log('%cBackend API: '+API_BASE, 'color:#06B6D4;font-size:12px');
});