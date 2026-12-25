const html = htm.bind(React.createElement);
const {useState, useEffect} = React;
const api = async (path, body) => {
  const r = await fetch('/api/v1' + path, body && {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
  const d = await r.json();
  if (!r.ok) {
    const detail = d && d.detail;
    const message = typeof detail === 'string' ? detail : detail && detail.message ? detail.message : JSON.stringify(detail);
    const err = new Error(message);
    err.detail = detail;
    throw err;
  }
  return d;
};
const CHECKS = {incident_details:'Incident details and duration', temperature_checked:'Temperature within SOP limit', recovery_reading:'Post-incident recovery reading', inspection_record:'Post-incident inspection record'};
const FIELDS = {equipment_id:'Equipment ID', shift_name:'Shift', outgoing_operator:'Outgoing operator', incoming_operator:'Incoming operator', incident_time:'Incident time (ISO, optional)', current_temperature:'Current temperature (°C, optional)', incident_duration_minutes:'Duration (minutes, optional)'};
const LABELS = {verification:'Verification', extracted_fact:'Extracted facts (AI reading)', missing_information:'Missing information', unresolved_task:'Unresolved tasks', validation:'Rule checks', sop_evidence:'SOP evidence', uncertainty:'Uncertainties'};
const Pages = window.Pages = window.Pages || {};
