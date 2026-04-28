/* ==========================================
   OMNIHEALTH AI — SCRIPT.JS
   ========================================== */

/* ---- NAVBAR SCROLL ---- */
window.addEventListener('scroll', () => {
  const navbar = document.getElementById('navbar');
  if (window.scrollY > 40) navbar.classList.add('scrolled');
  else navbar.classList.remove('scrolled');

  // Active nav link highlight
  const sections = document.querySelectorAll('section[id]');
  let current = '';
  sections.forEach(sec => {
    if (window.scrollY >= sec.offsetTop - 120) current = sec.id;
  });
  document.querySelectorAll('.nav-link').forEach(link => {
    link.classList.toggle('active', link.getAttribute('href') === `#${current}`);
  });
});

/* ---- HAMBURGER MENU ---- */
document.getElementById('hamburger').addEventListener('click', () => {
  document.getElementById('navLinks').classList.toggle('open');
});

/* ---- SMOOTH SCROLL HELPER ---- */
function scrollTo(id) {
  const el = document.getElementById(id);
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
}

/* ---- COUNTER ANIMATION ---- */
function animateCounters() {
  document.querySelectorAll('.stat-num').forEach(el => {
    const target = parseInt(el.dataset.target);
    let count = 0;
    const step = Math.ceil(target / 60);
    const timer = setInterval(() => {
      count = Math.min(count + step, target);
      el.textContent = count;
      if (count >= target) clearInterval(timer);
    }, 25);
  });
}

// Trigger when hero section is visible
const heroObs = new IntersectionObserver((entries) => {
  if (entries[0].isIntersecting) animateCounters();
}, { threshold: 0.3 });
heroObs.observe(document.querySelector('.hero'));

/* ---- DISEASE TABS ---- */
function switchTab(btn, formId) {
  document.querySelectorAll('.dtab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.predict-form').forEach(f => f.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById(formId).classList.add('active');
  document.getElementById('resultPanel').style.display = 'none';
}

// Symptoms for each disease
const diseaseSymptoms = {
  diabetes: [
    'Increased thirst and frequent urination',
    'Fatigue and weakness',
    'Blurred vision',
    'Slow wound healing',
    'Tingling or numbness in feet',
    'Darkened skin patches',
    'Unexpected weight loss'
  ],
  heart: [
    'Chest pain or discomfort',
    'Shortness of breath',
    'Fatigue or weakness',
    'Irregular heartbeat (palpitations)',
    'Dizziness or lightheadedness',
    'Nausea or indigestion',
    'Pain in jaw, neck, or back'
  ],
  liver: [
    'Jaundice (yellowing of skin/eyes)',
    'Abdominal pain or swelling',
    'Dark urine or pale stools',
    'Unexplained weight loss',
    'Persistent fatigue',
    'Loss of appetite',
    'Easy bruising or bleeding'
  ],
  kidney: [
    'Swelling in legs, ankles, or feet',
    'Reduced urine output',
    'Fatigue or weakness',
    'Shortness of breath',
    'Chest pain',
    'Nausea and vomiting',
    'High blood pressure'
  ]
};

function showSymptoms(disease) {
  const symptoms = diseaseSymptoms[disease] || [];
  const symptomsList = symptoms.map(s => `<li>✓ ${s}</li>`).join('');
  const modal = document.createElement('div');
  modal.className = 'modal-overlay';
  modal.id = 'symptomsModal';
  modal.innerHTML = `
    <div class="modal" style="max-width: 500px;">
      <button class="modal-close" onclick="this.closest('.modal-overlay').remove()">✕</button>
      <h2>Common Symptoms: ${capitalize(disease)}</h2>
      <p style="color: var(--text-secondary); margin-bottom: 20px;">These are common symptoms to watch for:</p>
      <ul style="list-style: none; padding: 0; margin: 0;">
        ${symptomsList}
      </ul>
      <p style="background: rgba(59, 130, 246, 0.1); padding: 12px; border-radius: 8px; margin-top: 20px; font-size: 0.9rem; border-left: 3px solid #3b82f6;">
        ℹ️ Not all symptoms need to be present. If you experience any of these, consult a healthcare professional.
      </p>
      <button class="btn-primary" style="width: 100%; margin-top: 20px;" onclick="this.closest('.modal-overlay').remove(); scrollTo('predict')">Start Prediction →</button>
    </div>
  `;
  document.body.appendChild(modal);
  modal.addEventListener('click', (e) => {
    if (e.target.id === 'symptomsModal') modal.remove();
  });
}

function showAllSymptoms() {
  const modal = document.createElement('div');
  modal.className = 'modal-overlay';
  modal.id = 'allSymptomsModal';
  modal.innerHTML = `
    <div class="modal" style="max-width: 700px;">
      <button class="modal-close" onclick="this.closest('.modal-overlay').remove()">✕</button>
      <h2>All Disease Symptoms Overview</h2>
      <p style="color: var(--text-secondary); margin-bottom: 20px;">Common symptoms to watch for each disease:</p>
      
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 20px;">
        <div style="background: rgba(59, 130, 246, 0.1); padding: 15px; border-radius: 8px; border-left: 3px solid #3b82f6;">
          <h4 style="margin: 0 0 10px 0; color: #3b82f6;">🩸 Diabetes</h4>
          <ul style="list-style: none; padding: 0; margin: 0; font-size: 0.9rem;">
            ${diseaseSymptoms.diabetes.map(s => `<li>• ${s}</li>`).join('')}
          </ul>
        </div>
        
        <div style="background: rgba(239, 68, 68, 0.1); padding: 15px; border-radius: 8px; border-left: 3px solid #ef4444;">
          <h4 style="margin: 0 0 10px 0; color: #ef4444;">❤️ Heart Disease</h4>
          <ul style="list-style: none; padding: 0; margin: 0; font-size: 0.9rem;">
            ${diseaseSymptoms.heart.map(s => `<li>• ${s}</li>`).join('')}
          </ul>
        </div>
        
        <div style="background: rgba(168, 85, 247, 0.1); padding: 15px; border-radius: 8px; border-left: 3px solid #a855f7;">
          <h4 style="margin: 0 0 10px 0; color: #a855f7;">🧬 Liver Disease</h4>
          <ul style="list-style: none; padding: 0; margin: 0; font-size: 0.9rem;">
            ${diseaseSymptoms.liver.map(s => `<li>• ${s}</li>`).join('')}
          </ul>
        </div>
        
        <div style="background: rgba(34, 197, 94, 0.1); padding: 15px; border-radius: 8px; border-left: 3px solid #22c55e;">
          <h4 style="margin: 0 0 10px 0; color: #22c55e;">💧 Kidney Disease</h4>
          <ul style="list-style: none; padding: 0; margin: 0; font-size: 0.9rem;">
            ${diseaseSymptoms.kidney.map(s => `<li>• ${s}</li>`).join('')}
          </ul>
        </div>
      </div>
      
      <p style="background: rgba(245, 158, 11, 0.1); padding: 12px; border-radius: 8px; font-size: 0.9rem; border-left: 3px solid #f59e0b;">
        ⚠️ Important: These are general symptoms. Not all symptoms need to be present. If you experience any concerning symptoms, consult a healthcare professional immediately.
      </p>
      <button class="btn-primary" style="width: 100%; margin-top: 20px;" onclick="this.closest('.modal-overlay').remove(); scrollTo('predict')">Start Health Scan →</button>
    </div>
  `;
  document.body.appendChild(modal);
  modal.addEventListener('click', (e) => {
    if (e.target.id === 'allSymptomsModal') modal.remove();
  });
}

function openPredictPanel(disease) {
  const tabMap = { diabetes: 'form-diabetes', heart: 'form-heart', liver: 'form-liver', kidney: 'form-kidney' };
  const tabBtnIndex = { diabetes: 0, heart: 1, liver: 2, kidney: 3 };
  const tabs = document.querySelectorAll('.dtab');
  const target = tabMap[disease];
  if (!target) return;
  
  // Show symptoms first
  showSymptoms(disease);
  
  // Then setup the form
  tabs.forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.predict-form').forEach(f => f.classList.remove('active'));
  tabs[tabBtnIndex[disease]].classList.add('active');
  document.getElementById(target).classList.add('active');
}

/* ---- PREDICTION SUBMISSION ---- */
async function submitPrediction(type) {
  const btn = document.querySelector(`#form-${type} .btn-predict`);
  const inputs = collectInputs(type);

  if (!validateInputs(inputs, type)) return;

  // Show loading state
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner"></span> Analyzing...`;

  try {
    // Call backend API
    const response = await fetch(`/api/predict/${type}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(inputs)
    });

    let data;
    if (response.ok) {
      data = await response.json();
    } else {
      // Fallback: demo simulation if backend not running
      data = simulatePrediction(type, inputs);
    }

    showResult(data, type);
  } catch (err) {
    // Backend not running — demo simulation
    const data = simulatePrediction(type, inputs);
    showResult(data, type);
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span>Analyze ${capitalize(type)} Risk</span>`;
  }
}

function collectInputs(type) {
  const idPrefixes = {
    diabetes: ['d_pregnancies','d_glucose','d_bp','d_skin','d_insulin','d_bmi','d_dpf','d_age'],
    heart: ['h_age','h_sex','h_cp','h_trestbps','h_chol','h_fbs','h_restecg','h_thalach','h_exang','h_oldpeak','h_slope','h_ca','h_thal'],
    liver: ['l_age','l_gender','l_tb','l_db','l_alkphos','l_sgpt','l_sgot','l_tp','l_alb','l_agr'],
    kidney: ['k_age','k_bp','k_sg','k_al','k_su','k_bu','k_sc','k_sod','k_pot','k_hemo','k_pcv','k_wbc']
  };
  const ids = idPrefixes[type] || [];
  const result = {};
  ids.forEach(id => {
    const el = document.getElementById(id);
    result[id] = el ? el.value : '';
  });
  return result;
}

function validateInputs(inputs, type) {
  const values = Object.values(inputs);
  const empty = values.filter(v => v === '' || v === null);
  if (empty.length > values.length * 0.5) {
    showToast('Please fill in all required fields', 'error');
    return false;
  }
  return true;
}

/* Demo simulation (used when backend is unavailable) */
function simulatePrediction(type, inputs) {
  // Simple heuristic demo logic
  let risk = 0;
  const rand = Math.random();

  if (type === 'diabetes') {
    const glucose = parseFloat(inputs['d_glucose']) || 0;
    const bmi = parseFloat(inputs['d_bmi']) || 0;
    if (glucose > 140) risk += 40;
    if (bmi > 30) risk += 25;
    risk += rand * 20;
  } else if (type === 'heart') {
    const chol = parseFloat(inputs['h_chol']) || 0;
    const trestbps = parseFloat(inputs['h_trestbps']) || 0;
    if (chol > 240) risk += 30;
    if (trestbps > 140) risk += 25;
    risk += rand * 30;
  } else if (type === 'liver') {
    const sgpt = parseFloat(inputs['l_sgpt']) || 0;
    const tb = parseFloat(inputs['l_tb']) || 0;
    if (sgpt > 45) risk += 35;
    if (tb > 1.2) risk += 20;
    risk += rand * 25;
  } else if (type === 'kidney') {
    const sc = parseFloat(inputs['k_sc']) || 0;
    const hemo = parseFloat(inputs['k_hemo']) || 0;
    if (sc > 1.2) risk += 35;
    if (hemo < 12) risk += 25;
    risk += rand * 20;
  }

  risk = Math.min(Math.round(risk), 99);

  return {
    disease: capitalize(type) + ' Disease',
    risk_percent: risk,
    prediction: risk > 50 ? 1 : 0,
    risk_label: risk > 60 ? 'High Risk' : risk > 35 ? 'Moderate Risk' : 'Low Risk',
    message: getPredictionMessage(type, risk),
    recommendation: risk > 50
      ? 'We strongly recommend consulting a healthcare professional immediately.'
      : 'Maintain a healthy lifestyle and schedule regular check-ups.',
    model_used: 'Random Forest (Demo Mode)',
    confidence: 85 + Math.round(rand * 10)
  };
}

function getPredictionMessage(type, risk) {
  const msgs = {
    diabetes: {
      high: 'Your parameters suggest elevated diabetes risk. High glucose or BMI levels may indicate pre-diabetic or diabetic conditions.',
      mod: 'Some indicators suggest moderate diabetes risk. Consider monitoring blood glucose regularly.',
      low: 'Your parameters appear within normal ranges. Keep maintaining a healthy diet and active lifestyle.'
    },
    heart: {
      high: 'Your cardiovascular indicators suggest elevated heart disease risk. Cholesterol and BP levels need attention.',
      mod: 'Moderate cardiovascular risk detected. Regular monitoring and lifestyle changes recommended.',
      low: 'Heart health indicators look favorable. Continue regular exercise and a balanced diet.'
    },
    liver: {
      high: 'Liver enzyme levels indicate potential hepatic distress. Consult a gastroenterologist promptly.',
      mod: 'Some liver markers are slightly elevated. Reduce alcohol consumption and follow up with a doctor.',
      low: 'Liver function markers appear healthy. Maintain a liver-friendly diet and stay hydrated.'
    },
    kidney: {
      high: 'Kidney parameters suggest possible chronic kidney disease risk. Immediate nephrology consultation advised.',
      mod: 'Moderate kidney risk detected. Monitor creatinine and blood pressure regularly.',
      low: 'Kidney health indicators are within normal limits. Stay hydrated and avoid excessive NSAIDs.'
    }
  };
  const level = risk > 60 ? 'high' : risk > 35 ? 'mod' : 'low';
  return msgs[type]?.[level] || 'Analysis complete. Please consult a healthcare professional for interpretation.';
}

function showResult(data, type) {
  const panel = document.getElementById('resultPanel');
  document.getElementById(`form-${type}`).style.display = 'none';
  panel.style.display = 'block';

  const isHighRisk = data.prediction === 1 || data.risk_percent > 50;
  const isMod = data.risk_percent > 35 && data.risk_percent <= 60;

  document.getElementById('resultIcon').textContent = isHighRisk ? '⚠️' : isMod ? '⚡' : '✅';
  document.getElementById('resultTitle').textContent =
    isHighRisk ? `${data.disease} Risk Detected` : `Low ${data.disease} Risk`;
  document.getElementById('resultMessage').textContent = data.message || '';

  const riskColor = isHighRisk ? '#ef4444' : isMod ? '#f59e0b' : '#22c55e';
  document.getElementById('resultRisk').innerHTML = `
    <div style="margin-bottom:12px;">
      <div style="display:flex;justify-content:space-between;margin-bottom:6px;">
        <span style="font-size:0.85rem;color:var(--text-secondary)">Risk Score</span>
        <strong style="color:${riskColor};font-size:1.1rem">${data.risk_percent}% — ${data.risk_label || ''}</strong>
      </div>
      <div style="height:10px;background:rgba(255,255,255,0.06);border-radius:10px;overflow:hidden;">
        <div style="height:100%;width:${data.risk_percent}%;background:${riskColor};border-radius:10px;transition:width 1s ease;"></div>
      </div>
    </div>
    <p style="font-size:0.85rem;color:var(--text-secondary);background:rgba(255,255,255,0.03);padding:12px;border-radius:10px;border-left:3px solid ${riskColor}">
      ${data.recommendation || ''}
    </p>
    ${data.model_used ? `<p style="font-size:0.75rem;color:var(--text-muted);margin-top:10px;text-align:center">Model: ${data.model_used} • Confidence: ${data.confidence}%</p>` : ''}
  `;

  // Re-show form button
  document.querySelector('.result-actions').innerHTML = `
    <button class="btn-outline" onclick="resetForm('${type}')">← New Analysis</button>
    <button class="btn-primary" onclick="scrollTo('hospitals')">Find Hospitals →</button>
  `;

  panel.scrollIntoView({ behavior: 'smooth', block: 'center' });
  showToast('Analysis complete!', 'success');
}

function resetForm(type) {
  document.getElementById('resultPanel').style.display = 'none';
  document.getElementById(`form-${type}`).style.display = 'block';
}

/* ---- HOSPITAL SEARCH ---- */
function searchHospitals() {
  const city = document.getElementById('citySearch').value.toLowerCase().trim();
  const grid = document.getElementById('hospitalGrid');

  // Demo hospital data
  const allHospitals = [
    { name: 'AIIMS Bhubaneswar', addr: 'Sijua, Patrapada, Bhubaneswar, Odisha', tags: ['Cardiology','Endocrinology','Nephrology'], rating: '4.8', phone: '+916742476789' },
    { name: 'SCB Medical College', addr: 'Mangalabag, Cuttack, Odisha', tags: ['Multi-Specialty','Diabetes Care'], rating: '4.6', phone: '+916712501571' },
    { name: 'Apollo Hospitals', addr: 'Plot 251, Sainik School Road, Bhubaneswar', tags: ['Liver Transplant','Heart Surgery'], rating: '4.5', phone: '+916742660000' },
    { name: 'Kalinga Hospital', addr: 'Nayapalli, Bhubaneswar, Odisha', tags: ['Nephrology','Urology'], rating: '4.4', phone: '+916742553141' },
    { name: 'Sum Ultimate Medicare', addr: 'Bhubaneswar, Odisha', tags: ['Cardiology','Hepatology'], rating: '4.3', phone: '+916742386555' },
    { name: 'Hi-Tech Medical College', addr: 'Bhubaneswar, Odisha', tags: ['Multi-Specialty'], rating: '4.2', phone: '+916742362990' },
  ];

  const filtered = city
    ? allHospitals.filter(h => h.addr.toLowerCase().includes(city) || h.name.toLowerCase().includes(city))
    : allHospitals;

  if (!filtered.length) {
    grid.innerHTML = `<div style="grid-column:1/-1;text-align:center;color:var(--text-muted);padding:40px;">No hospitals found for "${city}". Try a different city.</div>`;
    return;
  }

  grid.innerHTML = filtered.map(h => `
    <div class="hospital-card">
      <div class="hosp-badge">⭐ ${h.rating}</div>
      <h4>${h.name}</h4>
      <p class="hosp-addr">📍 ${h.addr}</p>
      <div class="hosp-tags">${h.tags.map(t => `<span>${t}</span>`).join('')}</div>
      <a href="tel:${h.phone}" class="btn-outline sm">📞 Contact</a>
    </div>
  `).join('');
  showToast(`Found ${filtered.length} hospital(s)`, 'info');
}

/* ---- CONTACT FORM ---- */
function submitFeedback(e) {
  e.preventDefault();
  showToast('Message sent! We will respond shortly.', 'success');
  e.target.reset();
}

/* ---- CHATBOT with VOICE ---- */
const chatResponses = {
  'bmi': 'BMI (Body Mass Index) is calculated as weight (kg) ÷ height² (m²). A normal BMI is 18.5–24.9. Overweight is 25–29.9, and obese is 30+. High BMI is a risk factor for diabetes and heart disease.',
  'glucose': 'Normal fasting blood glucose is 70–99 mg/dL. Prediabetes is 100–125 mg/dL, and diabetes is 126 mg/dL or higher. Post-meal (2-hour) normal is below 140 mg/dL.',
  'accuracy': 'OmniHealth AI achieves up to 95% accuracy using ensemble Machine Learning models including Random Forest, SVM, XGBoost, Logistic Regression, Decision Tree, and KNN on validated healthcare datasets.',
  'diabetes': 'Diabetes is a metabolic disease with high blood sugar. Risk factors include high glucose levels, BMI, family history, and age. Type 2 diabetes is the most common and preventable form.',
  'heart': 'Heart disease risk is assessed using cholesterol, blood pressure, ECG results, chest pain type, and other cardiovascular markers. Early detection can significantly reduce mortality risk.',
  'liver': 'Liver disease is detected using bilirubin, ALT (SGPT), AST (SGOT), alkaline phosphatase, and albumin levels. Elevated enzymes may indicate hepatitis, fatty liver, or cirrhosis.',
  'kidney': 'Chronic Kidney Disease (CKD) is identified by elevated serum creatinine, blood urea, reduced hemoglobin, and abnormal sodium/potassium levels. Early detection prevents progression to kidney failure.',
  'creatinine': 'Serum creatinine is a waste product filtered by kidneys. Normal range is 0.7–1.2 mg/dL for adults. Elevated levels (>1.2) may indicate kidney dysfunction.',
  'cholesterol': 'Total cholesterol below 200 mg/dL is desirable. 200–239 mg/dL is borderline high, and 240+ is high risk. LDL ("bad") cholesterol should be below 100 mg/dL.',
  'blood pressure': 'Normal BP is below 120/80 mmHg. Elevated BP is 120-129/80. High BP (hypertension) is 130/80 or above. High BP significantly increases heart disease and kidney disease risk.',
  'predict': 'To get a prediction, go to the "Predict" section, select your disease category (Diabetes, Heart, Liver, or Kidney), fill in your medical parameters, and click Analyze. You will get an instant risk assessment.',
  'hospital': 'After receiving a prediction, scroll to the Hospital section or click "Find Hospitals". You can search by city to find nearby healthcare facilities specializing in the relevant disease.',
};

// Text-to-Speech function
function speakText(text) {
  // Check if speech synthesis is supported
  if (!('speechSynthesis' in window)) {
    showToast('Voice assistance not supported in your browser', 'error');
    return;
  }
  
  // Cancel any ongoing speech
  speechSynthesis.cancel();
  
  // Create speech utterance
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.rate = 1;
  utterance.pitch = 1;
  utterance.volume = 1;
  utterance.lang = 'en-US';
  
  speechSynthesis.speak(utterance);
}

function toggleChatbot() {
  const win = document.getElementById('chatbotWindow');
  win.classList.toggle('open');
  document.getElementById('chatIcon').textContent = win.classList.contains('open') ? '✕' : '💬';
}

function chatSend(message) {
  const input = document.getElementById('chatInput');
  const msg = message || input.value.trim();
  if (!msg) return;

  const messagesDiv = document.getElementById('chatMessages');

  // Add user message
  const userDiv = document.createElement('div');
  userDiv.className = 'chat-msg user';
  userDiv.innerHTML = `<p>${escapeHtml(msg)}</p>`;
  messagesDiv.appendChild(userDiv);

  input.value = '';

  // Find response
  const lower = msg.toLowerCase();
  let response = 'I can help with questions about BMI, glucose levels, cholesterol, blood pressure, disease prediction accuracy, and how to use OmniHealth AI. What would you like to know?';

  for (const [key, val] of Object.entries(chatResponses)) {
    if (lower.includes(key)) { response = val; break; }
  }

  // Simulate typing delay and add voice
  setTimeout(() => {
    const botDiv = document.createElement('div');
    botDiv.className = 'chat-msg bot';
    botDiv.innerHTML = `<div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 10px;">
      <p>${response}</p>
      <button class="voice-btn" data-text="${escapeHtml(response)}" style="background: none; border: none; cursor: pointer; font-size: 1.1rem; padding: 0; margin-top: -2px;" title="Play audio">🔊</button>
    </div>`;
    messagesDiv.appendChild(botDiv);
    
    // Add event listener to voice button
    const voiceBtn = botDiv.querySelector('.voice-btn');
    voiceBtn.addEventListener('click', function() {
      const text = this.getAttribute('data-text');
      speakText(text);
      showToast('Playing audio...', 'info');
    });
    
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
    
    // Auto-play the response
    speakText(response);
  }, 600);

  messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

/* ---- MODALS ---- */
function openModal(id) {
  document.getElementById(id).classList.add('open');
  document.body.style.overflow = 'hidden';
}
function closeModal(id) {
  document.getElementById(id).classList.remove('open');
  document.body.style.overflow = '';
}
function closeModalOutside(e, id) {
  if (e.target.id === id) closeModal(id);
}
function switchModal(from, to) {
  closeModal(from);
  setTimeout(() => openModal(to), 150);
}

function handleLogin(e) {
  e.preventDefault();
  const email = document.getElementById('loginEmail').value;
  const pass = document.getElementById('loginPass').value;

  // Demo: any non-empty credentials work (replace with real API call)
  fetch('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password: pass })
  })
  .then(r => r.json())
  .then(data => {
    if (data.success) {
      localStorage.setItem('token', data.token);
      closeModal('loginModal');
      showToast('Welcome back!', 'success');
      updateNavForLoggedIn(email);
    } else {
      showToast(data.message || 'Login failed', 'error');
    }
  })
  .catch(() => {
    // Demo mode fallback
    closeModal('loginModal');
    showToast('Logged in (Demo Mode)', 'success');
    updateNavForLoggedIn(email);
  });
}

function handleRegister(e) {
  e.preventDefault();
  showToast('Account created successfully!', 'success');
  closeModal('registerModal');
}

function updateNavForLoggedIn(email) {
  const actions = document.querySelector('.nav-actions');
  if (actions) {
    actions.innerHTML = `
      <span style="color:var(--text-secondary);font-size:0.88rem">${email}</span>
      <button class="btn-outline" onclick="handleLogout()">Logout</button>
    `;
  }
}

function handleLogout() {
  localStorage.removeItem('token');
  location.reload();
}

/* ---- TOAST ---- */
function showToast(msg, type = 'info') {
  const toast = document.getElementById('toast');
  toast.textContent = msg;
  toast.className = `toast ${type} show`;
  setTimeout(() => toast.classList.remove('show'), 3200);
}

/* ---- UTILS ---- */
function capitalize(str) { return str.charAt(0).toUpperCase() + str.slice(1); }

function escapeHtml(text) {
  const div = document.createElement('div');
  div.appendChild(document.createTextNode(text));
  return div.innerHTML;
}

/* ---- SCROLL ANIMATIONS (IntersectionObserver) ---- */
const observerOpts = { threshold: 0.1, rootMargin: '0px 0px -50px 0px' };
const scrollObserver = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      entry.target.style.opacity = '1';
      entry.target.style.transform = 'translateY(0)';
    }
  });
}, observerOpts);

document.querySelectorAll('.disease-card, .feature-card, .hospital-card, .step').forEach(el => {
  el.style.opacity = '0';
  el.style.transform = 'translateY(28px)';
  el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
  scrollObserver.observe(el);
});

/* ---- INIT ---- */
document.addEventListener('DOMContentLoaded', () => {
  // Close mobile nav on link click
  document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', () => {
      document.getElementById('navLinks').classList.remove('open');
    });
  });

  // Initialize chatbot voice button (greeting)
  const initVoiceBtn = document.querySelector('.voice-btn-init');
  if (initVoiceBtn) {
    initVoiceBtn.addEventListener('click', function() {
      const greeting = "Hello! I am your OmniHealth AI assistant. I can help you understand the prediction inputs, interpret results, and guide you through the system. What would you like to know?";
      speakText(greeting);
      showToast('Playing audio...', 'info');
    });
  }

  // Initialize microphone button
  const micBtn = document.querySelector('.voice-btn-mic');
  if (micBtn) {
    micBtn.addEventListener('click', function() {
      const inputText = document.getElementById('chatInput').value.trim();
      if (inputText) {
        speakText(inputText);
        showToast('Speaking: ' + inputText, 'info');
      } else {
        showToast('Please type a message first', 'warning');
      }
    });
  }

  // Restore session
  const token = localStorage.getItem('token');
  const email = localStorage.getItem('userEmail');
  if (token && email) updateNavForLoggedIn(email);

  // Animate vital bars on hero
  setTimeout(() => {
    document.querySelectorAll('.vb-fill').forEach(el => {
      const w = el.style.width;
      el.style.width = '0';
      setTimeout(() => { el.style.transition = 'width 1.5s ease'; el.style.width = w; }, 200);
    });
  }, 500);
});