"use client";

import { useState, useEffect } from "react";
import { appointments } from "@/lib/api";

export default function BookingPage() {
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [selectedDate, setSelectedDate] = useState("");
  const [slots, setSlots] = useState<string[]>([]);
  const [selectedSlot, setSelectedSlot] = useState("");
  const [loadingSlots, setLoadingSlots] = useState(false);
  const [form, setForm] = useState({ name: "", phone: "", date_of_birth: "", gender: "male", reason: "" });
  const [submitting, setSubmitting] = useState(false);
  const [booked, setBooked] = useState<{ id: string; care_link?: string } | null>(null);

  // Min date = tomorrow
  const tomorrow = new Date(); tomorrow.setDate(tomorrow.getDate() + 1);
  const minDate = tomorrow.toISOString().split("T")[0];

  useEffect(() => {
    if (!selectedDate) return;
    setLoadingSlots(true);
    appointments.slots(selectedDate).then(setSlots).finally(() => setLoadingSlots(false));
  }, [selectedDate]);

  async function handleBook() {
    setSubmitting(true);
    try {
      const result = await appointments.book({
        ...form,
        date: selectedDate,
        time_slot: selectedSlot,
      });
      setBooked(result);
      setStep(3);
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : "Booking failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg-base)", display: "flex", alignItems: "flex-start", justifyContent: "center", padding: "2rem 1rem" }}>
      {/* Background effect */}
      <div style={{ position: "fixed", top: "10%", right: "-10%", width: 500, height: 500, borderRadius: "50%", background: "radial-gradient(circle, rgba(99,102,241,0.07) 0%, transparent 70%)", pointerEvents: "none" }} />
      <div style={{ position: "fixed", bottom: "10%", left: "-10%", width: 400, height: 400, borderRadius: "50%", background: "radial-gradient(circle, rgba(20,184,166,0.05) 0%, transparent 70%)", pointerEvents: "none" }} />

      <div style={{ width: "100%", maxWidth: 520 }}>
        {/* Header */}
        <div style={{ textAlign: "center", marginBottom: "2rem" }}>
          <div style={{ width: 52, height: 52, borderRadius: 14, background: "linear-gradient(135deg, var(--brand-600), var(--teal-500))", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "1.5rem", margin: "0 auto 0.875rem", boxShadow: "0 0 25px rgba(99,102,241,0.3)" }}>🏥</div>
          <h1 style={{ fontSize: "1.625rem" }}>Book an Appointment</h1>
          <p style={{ color: "var(--text-tertiary)", fontSize: "0.875rem", marginTop: "0.25rem" }}>Dr. Naik's Clinic · Online Booking</p>
        </div>

        {/* Progress */}
        <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1.5rem" }}>
          {[1, 2, 3].map(s => (
            <div key={s} style={{ flex: 1, height: 4, borderRadius: 2, background: s <= step ? "linear-gradient(90deg, var(--brand-600), var(--teal-500))" : "var(--bg-elevated)", transition: "background 0.3s" }} />
          ))}
        </div>

        {/* Step 1: Date + Slot */}
        {step === 1 && (
          <div className="card" style={{ padding: "2rem" }}>
            <h3 style={{ marginBottom: "1.25rem" }}>📅 Choose Date & Time</h3>
            <div className="input-group" style={{ marginBottom: "1.25rem" }}>
              <label className="input-label">Date</label>
              <input id="booking-date" type="date" className="input" min={minDate} value={selectedDate} onChange={e => { setSelectedDate(e.target.value); setSelectedSlot(""); }} />
            </div>

            {selectedDate && (
              <div>
                <div className="input-label" style={{ marginBottom: "0.625rem" }}>Available Slots</div>
                {loadingSlots ? (
                  <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", padding: "1rem 0", color: "var(--text-secondary)", fontSize: "0.875rem" }}>
                    <div className="spinner" style={{ width: 16, height: 16 }} /> Loading slots…
                  </div>
                ) : slots.length === 0 ? (
                  <div className="alert alert-warning">No slots available on this date.</div>
                ) : (
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "0.5rem" }}>
                    {slots.map(slot => (
                      <button key={slot} id={`slot-${slot}`}
                        onClick={() => setSelectedSlot(slot)}
                        className={`btn ${selectedSlot === slot ? "btn-primary" : "btn-secondary"} btn-sm`}
                      >
                        {slot}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}

            <button className="btn btn-primary" style={{ width: "100%", marginTop: "1.5rem", height: 44 }} disabled={!selectedDate || !selectedSlot} onClick={() => setStep(2)}>
              Continue →
            </button>
          </div>
        )}

        {/* Step 2: Patient details */}
        {step === 2 && (
          <div className="card" style={{ padding: "2rem" }}>
            <h3 style={{ marginBottom: "1.25rem" }}>👤 Your Details</h3>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.875rem" }}>
              <div className="input-group">
                <label className="input-label">Full Name *</label>
                <input id="booking-name" className="input" placeholder="Ramesh Naik" value={form.name} onChange={e => setForm(p => ({ ...p, name: e.target.value }))} required />
              </div>
              <div className="input-group">
                <label className="input-label">Phone Number *</label>
                <input className="input" type="tel" placeholder="9876543210" value={form.phone} onChange={e => setForm(p => ({ ...p, phone: e.target.value }))} required />
              </div>
              <div className="grid-2" style={{ gap: "0.75rem" }}>
                <div className="input-group">
                  <label className="input-label">Date of Birth *</label>
                  <input className="input" type="date" value={form.date_of_birth} onChange={e => setForm(p => ({ ...p, date_of_birth: e.target.value }))} required />
                </div>
                <div className="input-group">
                  <label className="input-label">Gender</label>
                  <select className="input" value={form.gender} onChange={e => setForm(p => ({ ...p, gender: e.target.value }))}>
                    <option value="male">Male</option>
                    <option value="female">Female</option>
                    <option value="other">Other</option>
                  </select>
                </div>
              </div>
              <div className="input-group">
                <label className="input-label">Reason for Visit</label>
                <textarea className="input" placeholder="Fever, checkup, diabetes follow-up…" value={form.reason} onChange={e => setForm(p => ({ ...p, reason: e.target.value }))} style={{ minHeight: 80 }} />
              </div>
            </div>

            <div style={{ display: "flex", gap: "0.75rem", marginTop: "1.5rem" }}>
              <button className="btn btn-secondary" onClick={() => setStep(1)}>← Back</button>
              <button id="booking-confirm" className="btn btn-primary" style={{ flex: 1, height: 44 }} onClick={handleBook} disabled={submitting || !form.name || !form.phone || !form.date_of_birth}>
                {submitting ? <><span className="spinner" style={{ width: 16, height: 16 }} /> Booking…</> : "Confirm Appointment ✓"}
              </button>
            </div>
          </div>
        )}

        {/* Step 3: Confirmation */}
        {step === 3 && booked && (
          <div className="card" style={{ padding: "2.5rem", textAlign: "center" }}>
            <div style={{ fontSize: "3rem", marginBottom: "1rem" }}>✅</div>
            <h2 style={{ marginBottom: "0.5rem" }}>Appointment Confirmed!</h2>
            <p style={{ marginBottom: "1.5rem" }}>
              {form.name}, your appointment is on <strong>{selectedDate}</strong> at <strong>{selectedSlot}</strong>.
            </p>
            <div style={{ background: "var(--bg-elevated)", border: "1px solid var(--border)", borderRadius: "var(--radius-md)", padding: "1rem", marginBottom: "1.5rem", fontSize: "0.875rem" }}>
              📱 You'll receive care instructions and follow-up messages on your care page.
            </div>
            {booked.care_link && (
              <a href={booked.care_link} className="btn btn-primary" style={{ display: "block", width: "100%", textAlign: "center", padding: "0.75rem" }}>
                View Your Care Page →
              </a>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
