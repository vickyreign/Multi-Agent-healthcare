// Instant client-side zero-latency emergency red-flag check (mirrors backend deterministic rules).
// Never delays emergency warnings for network or AI processing.
const RULES = [
  {
    category: 'Cardiac Emergency Warning',
    regex: /\b(chest\s*(pain|pressure|tightness|heaviness|crushing|squeezing)|heart\s*attack|cardiac\s*arrest)\b/i,
    warning: 'Severe chest pain, pressure, or tightness can be a life-threatening cardiac emergency warning sign.',
  },
  {
    category: 'Breathing Emergency Warning',
    regex: /\b((can'?t|cannot|unable\s+to|difficulty|trouble|struggling\s+to)\s*breath(e|ing)|severe\s+(shortness\s+of\s+breath|breathlessness|asthma)|choking|blue\s+lips)\b/i,
    warning: 'Sudden or severe difficulty breathing or choking requires immediate emergency care.',
  },
  {
    category: 'Stroke Warning Signs',
    regex: /\b(stroke|face\s*droop(ing)?|slurred\s*speech|sudden\s*(weakness|numbness|confusion|vision\s*loss))\b/i,
    warning: 'Sudden facial drooping, arm weakness, slurred speech, or sudden numbness are critical emergency signs.',
  },
  {
    category: 'Mental Health Crisis Warning',
    regex: /\b(suicid(e|al)|kill\s*(my\s*self|myself)|want\s+to\s+die|end\s+my\s+life|self[\s-]*harm)\b/i,
    warning: 'Please reach out immediately for human support. Call 112 or Tele-MANAS at 14416 (free 24/7 India helpline).',
    extraHelpline: { name: 'Tele-MANAS (India 24/7)', number: '14416' },
  },
  {
    category: 'Severe Allergic Reaction Warning',
    regex: /\b(anaphylaxis|anaphylactic|swelling\s+of\s+(throat|tongue|lips|face)|throat\s+(closing|tightening|swelling))\b/i,
    warning: 'Swelling of the lips, tongue, face, or throat requires immediate emergency medical services.',
  },
  {
    category: 'Severe Trauma / Neurological Warning',
    regex: /\b(uncontrolled\s+bleeding|heavy\s+bleeding|coughing\s+(up\s+)?blood|vomiting\s+blood|unconscious|unresponsive|seizure|convulsions?|poison(ing|ed)?|overdose|severe\s+(head\s+injury|burns?))\b/i,
    warning: 'Heavy bleeding, unconsciousness, seizures, poisoning, overdose, or severe trauma require immediate emergency care.',
  },
];

export function checkClientEmergency(text = '') {
  if (!text || text.trim().length < 3) return null;
  const matched = [];
  const warnings = [];
  const extraHelplines = [];
  for (const r of RULES) {
    if (r.regex.test(text)) {
      matched.push(r.category);
      warnings.push(r.warning);
      if (r.extraHelpline) extraHelplines.push(r.extraHelpline);
    }
  }
  if (matched.length === 0) return null;
  return {
    emergency: true,
    severity: 'CRITICAL',
    country: 'India',
    primary_number: '112',
    ambulance_number: '108',
    categories: matched,
    warning_summary: warnings.join(' '),
    helplines: [
      { name: 'National Emergency Helpline (India)', number: '112' },
      { name: 'Ambulance / Medical Emergency (India)', number: '108' },
      ...extraHelplines,
    ],
    disclaimer:
      'IMPORTANT: Predefined automated emergency alert — NOT a medical diagnosis or treatment instruction. Seek immediate emergency care.',
  };
}
