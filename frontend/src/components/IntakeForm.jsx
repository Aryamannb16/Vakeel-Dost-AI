import { useState } from 'react';
import { ClipboardList, X } from 'lucide-react';

// Schema for each practice area
const FORMS = {
  s138: {
    label: 'S.138 NI Act — Cheque Dishonour',
    fields: [
      { name: 'drawer_name',    label: "Drawer's Name",                type: 'text',   required: true },
      { name: 'cheque_no',      label: 'Cheque Number',               type: 'text',   required: true },
      { name: 'cheque_date',    label: 'Cheque Date',                  type: 'date',   required: true },
      { name: 'bank_name',      label: 'Drawee Bank & Branch',         type: 'text',   required: true },
      { name: 'cheque_amount',  label: 'Cheque Amount (₹)',            type: 'number', required: true },
      { name: 'dishonour_date', label: 'Date of Dishonour / Return Memo', type: 'date', required: true },
      { name: 'dishonour_reason', label: 'Reason for Dishonour',       type: 'text',   placeholder: 'e.g. Funds insufficient' },
      { name: 'notice_date',    label: 'Date of Legal Notice Sent',    type: 'date',   required: true },
      { name: 'notice_mode',    label: 'Mode of Notice',               type: 'select', options: ['Speed Post', 'Registered Post', 'Courier', 'Email', 'WhatsApp'] },
      { name: 'reply_received', label: 'Reply Received?',              type: 'select', options: ['No', 'Yes — denying liability', 'Yes — part payment', 'Yes — promised to pay'] },
      { name: 'underlying_debt', label: 'Underlying Debt / Transaction', type: 'textarea', placeholder: 'Describe the loan, trade, or transaction behind the cheque' },
    ],
    build: (v) =>
      `Section 138 NI Act matter.\n\nDrawer: ${v.drawer_name}. Cheque No. ${v.cheque_no} dated ${v.cheque_date} for ₹${v.cheque_amount} drawn on ${v.bank_name}.\nDishonoured on ${v.dishonour_date} with reason: ${v.dishonour_reason || 'not stated'}.\nStatutory notice sent on ${v.notice_date} via ${v.notice_mode || 'post'}.\nReply status: ${v.reply_received || 'not received'}.\n\nUnderlying transaction: ${v.underlying_debt || 'not described'}.`,
  },

  bail: {
    label: 'Bail Application',
    fields: [
      { name: 'accused_name',   label: "Accused's Full Name",          type: 'text',   required: true },
      { name: 'fir_no',         label: 'FIR Number',                   type: 'text',   required: true },
      { name: 'ps_name',        label: 'Police Station',               type: 'text',   required: true },
      { name: 'arrest_date',    label: 'Date of Arrest',               type: 'date',   required: true },
      { name: 'sections',       label: 'Sections Charged',             type: 'text',   placeholder: 'e.g. 302, 307 IPC / BNS', required: true },
      { name: 'custody_type',   label: 'Current Custody',              type: 'select', options: ['Police Custody', 'Judicial Custody', 'Not Yet Arrested'] },
      { name: 'bail_type',      label: 'Bail Type Sought',             type: 'select', options: ['Regular Bail (S.437/439)', 'Anticipatory Bail (S.438)', 'Default Bail (S.167(2))'] },
      { name: 'prior_bail',     label: 'Prior Bail Applications',      type: 'select', options: ['None', 'Refused by Sessions Court', 'Refused by HC', 'Granted earlier, now cancelled'] },
      { name: 'role_in_offence', label: "Accused's Role / Version",   type: 'textarea', placeholder: "Describe the accused's role as per FIR and the defence version" },
      { name: 'grounds',        label: 'Special Grounds for Bail',     type: 'textarea', placeholder: 'Age, illness, roots in society, surety available, no flight risk, etc.' },
    ],
    build: (v) =>
      `Bail application for ${v.accused_name}. FIR No. ${v.fir_no}, PS: ${v.ps_name}. Arrest date: ${v.arrest_date}.\nSections: ${v.sections}. Custody: ${v.custody_type || 'judicial'}. Bail type: ${v.bail_type || 'regular'}.\nPrior applications: ${v.prior_bail || 'none'}.\n\nAccused's role: ${v.role_in_offence || 'not described'}.\nSpecial grounds: ${v.grounds || 'standard grounds'}.\n\nDraft a complete bail application with all necessary prayers and grounds.`,
  },

  divorce: {
    label: 'Divorce Petition',
    fields: [
      { name: 'petitioner',     label: 'Petitioner Name',              type: 'text',   required: true },
      { name: 'respondent',     label: 'Respondent Name',              type: 'text',   required: true },
      { name: 'marriage_date',  label: 'Date of Marriage',             type: 'date',   required: true },
      { name: 'marriage_place', label: 'Place of Marriage',            type: 'text' },
      { name: 'act',            label: 'Applicable Personal Law',      type: 'select', options: ['Hindu Marriage Act 1955', 'Special Marriage Act 1954', 'Muslim Personal Law', 'Parsi Marriage Act 1936', 'Indian Divorce Act 1869 (Christian)'] },
      { name: 'ground',         label: 'Ground(s) for Divorce',        type: 'select', options: ['Cruelty (mental/physical)', 'Desertion (2 years)', 'Mutual Consent', 'Adultery', 'Conversion', 'Unsoundness of mind', 'Irretrievable breakdown'] },
      { name: 'children',       label: 'Children (age & name)',        type: 'text',   placeholder: 'e.g. Arjun (8), Priya (5) — or None' },
      { name: 'custody_sought', label: 'Custody Sought',               type: 'select', options: ['Sole custody', 'Joint custody', 'No custody issue'] },
      { name: 'maintenance',    label: 'Maintenance / Alimony Sought', type: 'select', options: ['Yes — permanent', 'Yes — interim only', 'No'] },
      { name: 'facts',          label: 'Brief Facts',                  type: 'textarea', required: true, placeholder: 'When did the parties start living separately, nature of disputes, attempts at reconciliation' },
    ],
    build: (v) =>
      `Divorce petition under ${v.act || 'Hindu Marriage Act 1955'}.\n\nPetitioner: ${v.petitioner}. Respondent: ${v.respondent}.\nMarriage date: ${v.marriage_date}${v.marriage_place ? ', at ' + v.marriage_place : ''}.\nGround: ${v.ground}.\nChildren: ${v.children || 'None'}. Custody sought: ${v.custody_sought || 'not applicable'}.\nMaintenance: ${v.maintenance || 'not sought'}.\n\nFacts: ${v.facts}\n\nDraft a complete divorce petition including all prayers and a prayer for costs.`,
  },

  dv: {
    label: 'DV Act Application',
    fields: [
      { name: 'complainant',    label: 'Complainant (Aggrieved Person)', type: 'text',  required: true },
      { name: 'respondents',    label: 'Respondent(s)',                 type: 'text',   required: true, placeholder: 'Husband, in-laws — name each' },
      { name: 'relationship',   label: 'Relationship to Respondent',   type: 'select', options: ['Wife', 'Live-in partner', 'Daughter-in-law', 'Sister', 'Mother'] },
      { name: 'violence_type',  label: 'Type of Violence Suffered',    type: 'select', options: ['Physical', 'Emotional / mental', 'Sexual', 'Economic', 'Multiple types'] },
      { name: 'shared_household', label: 'Shared Household Address',   type: 'text',   required: true },
      { name: 'relief_sought',  label: 'Relief(s) Sought',             type: 'select', options: ['Protection Order', 'Residence Order', 'Monetary Relief', 'Custody of children', 'All of the above'] },
      { name: 'children',       label: 'Minor Children (custody)',     type: 'text',   placeholder: 'Names and ages — or None' },
      { name: 'dowry_demand',   label: 'Dowry / Property Demands',     type: 'select', options: ['Yes', 'No'] },
      { name: 'police_complaint', label: 'Prior Police Complaint',     type: 'select', options: ['Yes — FIR registered', 'Yes — NCR/DD only', 'No'] },
      { name: 'incidents',      label: 'Key Incidents of Violence',    type: 'textarea', required: true, placeholder: 'Describe 3-4 specific incidents with dates, what happened, any injuries or witnesses' },
    ],
    build: (v) =>
      `DV Act (PWDVA 2005) application.\n\nAggrieved person: ${v.complainant}. Respondent(s): ${v.respondents} (${v.relationship}).\nShared household: ${v.shared_household}.\nType of violence: ${v.violence_type}. Dowry demands: ${v.dowry_demand || 'not stated'}. Prior complaint: ${v.police_complaint || 'none'}.\nRelief sought: ${v.relief_sought}.\nChildren: ${v.children || 'none'}.\n\nIncidents: ${v.incidents}\n\nDraft a complete DV Act application (DIR + application for protection/residence/monetary relief) under PWDVA 2005.`,
  },

  mact: {
    label: 'Motor Accident Claim (MACT)',
    fields: [
      { name: 'claimant',       label: 'Claimant Name',                type: 'text',   required: true },
      { name: 'victim_name',    label: 'Victim Name (if different)',   type: 'text' },
      { name: 'accident_date',  label: 'Date of Accident',             type: 'date',   required: true },
      { name: 'accident_place', label: 'Place of Accident',            type: 'text',   required: true },
      { name: 'vehicle_nos',    label: 'Vehicle Numbers Involved',     type: 'text',   required: true },
      { name: 'insurance_co',   label: 'Insurance Company (if known)', type: 'text' },
      { name: 'nature_of_injury', label: 'Nature of Injury / Damages', type: 'textarea', required: true, placeholder: 'Fractures, permanent disability %, death — describe injuries and hospitalisation' },
      { name: 'fir_no',         label: 'FIR / Panchnama Number',       type: 'text' },
      { name: 'monthly_income', label: 'Victim/Deceased Monthly Income (₹)', type: 'number' },
      { name: 'occupation',     label: 'Occupation',                   type: 'text' },
      { name: 'age_at_accident', label: 'Age at Time of Accident',     type: 'number' },
    ],
    build: (v) =>
      `MACT claim under Section 166 Motor Vehicles Act 1988.\n\nClaimant: ${v.claimant}${v.victim_name ? '. Victim: ' + v.victim_name : ''}.\nAccident: ${v.accident_date} at ${v.accident_place}.\nVehicles: ${v.vehicle_nos}. Insurance: ${v.insurance_co || 'unknown'}.\nFIR: ${v.fir_no || 'not registered'}.\nVictim age: ${v.age_at_accident || 'unknown'}, occupation: ${v.occupation || 'unknown'}, monthly income: ₹${v.monthly_income || 'unknown'}.\n\nInjuries/damages: ${v.nature_of_injury}\n\nDraft a complete MACT petition with computation of compensation using multiplier method (2nd Schedule, MV Act), Sarla Verma formula where applicable.`,
  },

  consumer: {
    label: 'Consumer Complaint',
    fields: [
      { name: 'complainant',    label: 'Complainant Name',             type: 'text',   required: true },
      { name: 'opposite_party', label: 'Opposite Party (Company/Seller)', type: 'text', required: true },
      { name: 'product_service', label: 'Product / Service',           type: 'text',   required: true },
      { name: 'purchase_date',  label: 'Date of Purchase / Service',   type: 'date' },
      { name: 'amount_paid',    label: 'Amount Paid (₹)',              type: 'number' },
      { name: 'defect_date',    label: 'Date Defect / Deficiency Found', type: 'date' },
      { name: 'forum',          label: 'Forum to File At',             type: 'select', options: ['District Consumer Commission (< ₹50 lakhs)', 'State Consumer Commission (₹50 lakhs–₹2 crore)', 'National Consumer Commission (> ₹2 crore)'] },
      { name: 'relief_sought',  label: 'Relief / Compensation Sought', type: 'text',   placeholder: 'Replacement / refund / compensation — specify amount' },
      { name: 'complaint_sent', label: 'Prior Complaint to Company',   type: 'select', options: ['Yes — no reply', 'Yes — unsatisfactory reply', 'No'] },
      { name: 'facts',          label: 'Defect / Deficiency Details',  type: 'textarea', required: true, placeholder: 'Describe what went wrong, correspondence history, losses suffered' },
    ],
    build: (v) =>
      `Consumer complaint under Consumer Protection Act 2019.\n\nComplainant: ${v.complainant}. Opposite party: ${v.opposite_party}.\nProduct/service: ${v.product_service}. Purchase date: ${v.purchase_date || 'unknown'}. Amount: ₹${v.amount_paid || 'unknown'}.\nDefect/deficiency found: ${v.defect_date || 'unknown'}. Forum: ${v.forum || 'district'}.\nPrior complaint: ${v.complaint_sent || 'not sent'}. Relief sought: ${v.relief_sought}.\n\nFacts: ${v.facts}\n\nDraft a complete consumer complaint with relief including compensation for mental agony, litigation costs, and any consequential damages.`,
  },

  quashing: {
    label: 'FIR Quashing Petition',
    fields: [
      { name: 'petitioner',     label: 'Petitioner Name(s)',           type: 'text',   required: true },
      { name: 'fir_no',         label: 'FIR Number & Year',            type: 'text',   required: true },
      { name: 'ps_name',        label: 'Police Station',               type: 'text',   required: true },
      { name: 'sections',       label: 'Sections in FIR',              type: 'text',   required: true },
      { name: 'complainant',    label: "Complainant's Name",            type: 'text' },
      { name: 'charge_sheet',   label: 'Charge Sheet Filed?',          type: 'select', options: ['No', 'Yes'] },
      { name: 'ground',         label: 'Primary Ground for Quashing',  type: 'select', options: ['Dispute settled / compromise', 'No prima facie case', 'Abuse of process of court', 'Purely civil dispute', 'Inherent improbability', 'Malicious prosecution', 'Lack of jurisdiction'] },
      { name: 'settlement',     label: 'Settlement Reached?',          type: 'select', options: ['Yes — affidavit available', 'Partial settlement', 'No settlement — on merits'] },
      { name: 'facts',          label: 'Facts and Grounds in Detail',  type: 'textarea', required: true, placeholder: 'What happened, why the FIR is false/malicious/settledfull facts for S.482 CrPC / S.528 BNSS petition' },
    ],
    build: (v) =>
      `FIR Quashing petition under S.482 CrPC / S.528 BNSS.\n\nPetitioner(s): ${v.petitioner}. FIR No. ${v.fir_no}, PS: ${v.ps_name}.\nSections: ${v.sections}. Complainant: ${v.complainant || 'unknown'}.\nCharge sheet filed: ${v.charge_sheet || 'no'}. Ground: ${v.ground}.\nSettlement: ${v.settlement || 'none'}.\n\nFacts: ${v.facts}\n\nDraft a complete HC quashing petition citing relevant Supreme Court precedents (State of Haryana v. Bhajan Lal, Vinay Tyagi, etc.). Include prayer for stay of all consequential proceedings.`,
  },

  writ: {
    label: 'Writ Petition',
    fields: [
      { name: 'petitioner',     label: 'Petitioner Name(s)',           type: 'text',   required: true },
      { name: 'respondents',    label: 'Respondent(s) (State/Authority)', type: 'text', required: true },
      { name: 'writ_type',      label: 'Type of Writ',                 type: 'select', options: ['Mandamus', 'Certiorari', 'Habeas Corpus', 'Prohibition', 'Quo Warranto'] },
      { name: 'court',          label: 'Court',                        type: 'select', options: ['High Court (Art. 226)', 'Supreme Court (Art. 32)'] },
      { name: 'right_violated', label: 'Fundamental / Legal Right Violated', type: 'text', placeholder: 'e.g. Art.14, Art.21, Art.19(1)(g)', required: true },
      { name: 'impugned_order', label: 'Impugned Order / Action',      type: 'text',   placeholder: 'Date, authority, order number if any' },
      { name: 'urgency',        label: 'Urgency / Stay Required',      type: 'select', options: ['Urgent — stay required', 'Normal listing', 'Direction only'] },
      { name: 'facts',          label: 'Facts and Grounds',            type: 'textarea', required: true, placeholder: 'Background, the unconstitutional action, why Art.14/21 is violated, all grounds' },
    ],
    build: (v) =>
      `Writ Petition (${v.writ_type || 'Mandamus'}) under ${v.court || 'Art. 226 of the Constitution'}.\n\nPetitioner: ${v.petitioner}. Respondent(s): ${v.respondents}.\nRight violated: ${v.right_violated}. Impugned action: ${v.impugned_order || 'described below'}.\nUrgency: ${v.urgency || 'normal'}.\n\nFacts and grounds: ${v.facts}\n\nDraft a complete writ petition with full prayers, a prayer for interim relief/stay, and citation of applicable Supreme Court and HC precedents on the constitutional question.`,
  },
};

const PRACTICE_AREAS = Object.entries(FORMS).map(([key, { label }]) => ({ key, label }));

export default function IntakeForm({ onClose, onSubmit }) {
  const [area, setArea] = useState('s138');
  const [values, setValues] = useState({});
  const [errors, setErrors] = useState({});

  const schema = FORMS[area];

  const handleAreaChange = (a) => {
    setArea(a);
    setValues({});
    setErrors({});
  };

  const set = (name, val) => {
    setValues(prev => ({ ...prev, [name]: val }));
    if (errors[name]) setErrors(prev => { const e = { ...prev }; delete e[name]; return e; });
  };

  const validate = () => {
    const errs = {};
    schema.fields.forEach(f => {
      if (f.required && !values[f.name]?.toString().trim()) errs[f.name] = 'Required';
    });
    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!validate()) return;
    const query = schema.build(values);
    onSubmit(query, area);
    onClose();
  };

  return (
    <div className="intake-overlay">
      <div className="intake-modal">
        <div className="intake-header">
          <ClipboardList size={16} />
          <span>Client Intake Form</span>
          <button className="intake-close" onClick={onClose}><X size={15} /></button>
        </div>

        <div className="intake-area-select">
          {PRACTICE_AREAS.map(({ key, label }) => (
            <button
              key={key}
              className={`intake-area-btn${area === key ? ' active' : ''}`}
              onClick={() => handleAreaChange(key)}
              type="button"
            >
              {label}
            </button>
          ))}
        </div>

        <form className="intake-form-body" onSubmit={handleSubmit}>
          <div className="intake-fields">
            {schema.fields.map((f) => (
              <div key={f.name} className={`intake-field${f.type === 'textarea' ? ' full-width' : ''}`}>
                <label>
                  {f.label}
                  {f.required && <span className="intake-required"> *</span>}
                </label>

                {f.type === 'select' ? (
                  <select value={values[f.name] || ''} onChange={e => set(f.name, e.target.value)}>
                    <option value="">Select…</option>
                    {f.options.map(o => <option key={o} value={o}>{o}</option>)}
                  </select>
                ) : f.type === 'textarea' ? (
                  <textarea
                    value={values[f.name] || ''}
                    onChange={e => set(f.name, e.target.value)}
                    placeholder={f.placeholder || ''}
                    rows={3}
                  />
                ) : (
                  <input
                    type={f.type}
                    value={values[f.name] || ''}
                    onChange={e => set(f.name, e.target.value)}
                    placeholder={f.placeholder || ''}
                  />
                )}

                {errors[f.name] && <div className="intake-field-error">{errors[f.name]}</div>}
              </div>
            ))}
          </div>

          <div className="intake-footer">
            <p className="intake-hint">Fields will be formatted into a query and sent to the AI.</p>
            <button type="submit" className="intake-submit">Generate Query</button>
          </div>
        </form>
      </div>
    </div>
  );
}
