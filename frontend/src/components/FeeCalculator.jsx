import { useState } from 'react';
import { Calculator, X } from 'lucide-react';
import client from '../api/client';

const FORUMS = [
  { value: 'supreme_court',  label: 'Supreme Court' },
  { value: 'high_court',     label: 'High Court (Delhi)' },
  { value: 'district_court', label: 'District / Civil Court' },
  { value: 'consumer_forum', label: 'Consumer Forum' },
  { value: 'mact',           label: 'MACT' },
  { value: 'family_court',   label: 'Family Court' },
  { value: 'nclt',           label: 'NCLT' },
  { value: 'arbitration',    label: 'Arbitration' },
];

const SC_TYPES = [
  { value: 'slp_civil',       label: 'SLP (Civil)' },
  { value: 'slp_criminal',    label: 'SLP (Criminal)' },
  { value: 'writ_article_32', label: 'Writ (Art.32)' },
  { value: 'appeal_civil',    label: 'Civil Appeal' },
  { value: 'review_petition', label: 'Review Petition' },
];

const FAMILY_TYPES = [
  { value: 'divorce',          label: 'Divorce' },
  { value: 'mutual_consent',   label: 'Mutual Consent Divorce' },
  { value: 'maintenance_125',  label: 'Maintenance (S.125)' },
  { value: 'custody',          label: 'Custody' },
  { value: 'dv_application',   label: 'DV Act Application (free)' },
];

const needsAmount = ['high_court', 'district_court', 'consumer_forum', 'arbitration'];
const needsClaimType = ['supreme_court', 'family_court', 'nclt'];

function fmt(n) {
  if (!n && n !== 0) return '—';
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n);
}

export default function FeeCalculator({ onClose }) {
  const [forum, setForum] = useState('district_court');
  const [claimType, setClaimType] = useState('');
  const [amount, setAmount] = useState('');
  const [state, setState] = useState('Delhi');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleCalc = async () => {
    setLoading(true);
    try {
      const { data } = await client.post('/api/calculate-fee', {
        forum,
        claim_type: claimType,
        amount: parseFloat(amount) || 0,
        state,
      });
      setResult(data);
    } catch (e) {
      setResult({ error: 'Calculation failed. Please try again.' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fee-calc-overlay">
      <div className="fee-calc-modal">
        <div className="fee-calc-header">
          <Calculator size={16} />
          <span>Court Fee Calculator</span>
          <button className="fee-calc-close" onClick={onClose}><X size={15} /></button>
        </div>

        <div className="fee-calc-body">
          <div className="fee-field">
            <label>Forum / Court</label>
            <select value={forum} onChange={e => { setForum(e.target.value); setResult(null); setAmount(''); setClaimType(''); }}>
              {FORUMS.map(f => <option key={f.value} value={f.value}>{f.label}</option>)}
            </select>
          </div>

          {forum === 'supreme_court' && (
            <div className="fee-field">
              <label>Petition Type</label>
              <select value={claimType} onChange={e => setClaimType(e.target.value)}>
                <option value="">Select type</option>
                {SC_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
              </select>
            </div>
          )}

          {forum === 'family_court' && (
            <div className="fee-field">
              <label>Petition Type</label>
              <select value={claimType} onChange={e => setClaimType(e.target.value)}>
                <option value="">Select type</option>
                {FAMILY_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
              </select>
            </div>
          )}

          {needsAmount.includes(forum) && (
            <div className="fee-field">
              <label>Claim / Relief Amount (₹)</label>
              <input
                type="number"
                placeholder="e.g. 500000"
                value={amount}
                onChange={e => setAmount(e.target.value)}
              />
            </div>
          )}

          {['district_court', 'high_court', 'mact', 'family_court'].includes(forum) && (
            <div className="fee-field">
              <label>State</label>
              <input
                type="text"
                placeholder="e.g. Delhi, Maharashtra"
                value={state}
                onChange={e => setState(e.target.value)}
              />
            </div>
          )}

          <button className="fee-calc-btn" onClick={handleCalc} disabled={loading}>
            {loading ? 'Calculating...' : 'Calculate Fee'}
          </button>

          {result && (
            <div className="fee-result">
              {result.error ? (
                <div className="fee-error">{result.error}</div>
              ) : (
                <>
                  <div className="fee-amount-row">
                    <span className="fee-label">Court Fee</span>
                    <span className="fee-amount">
                      {result.fee === 0 ? 'NIL (free)' : result.fee ? fmt(result.fee) : 'Verify with registry'}
                    </span>
                  </div>
                  {result.capped_at && (
                    <div className="fee-note">Capped at {fmt(result.capped_at)}</div>
                  )}
                  {result.claim_amount > 0 && (
                    <div className="fee-note">On claim amount: {fmt(result.claim_amount)}</div>
                  )}
                  <div className="fee-disclaimer">⚠ {result.note}</div>
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
