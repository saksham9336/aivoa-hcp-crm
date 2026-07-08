import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { updateField, submitInteraction, resetForm } from "../store/interactionSlice";
import HCPSearchField from "./HCPSearchField";

const SENTIMENTS = ["Positive", "Neutral", "Negative"];

export default function LogInteractionForm() {
  const dispatch = useDispatch();
  const form = useSelector((state) => state.interaction.form);
  const status = useSelector((state) => state.interaction.status);

  const onField = (field) => (e) =>
    dispatch(updateField({ field, value: e.target.value }));

  const onListField = (field) => (e) => {
    const items = e.target.value
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    dispatch(updateField({ field, value: items }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    dispatch(submitInteraction());
  };

  return (
    <form onSubmit={handleSubmit}>
      <div className="field-row">
        <HCPSearchField />
        <div className="field">
          <label>Interaction Type</label>
          <select value={form.interaction_type} onChange={onField("interaction_type")}>
            <option>Meeting</option>
            <option>Call</option>
            <option>Email</option>
            <option>Event</option>
          </select>
        </div>
      </div>

      <div className="field-row">
        <div className="field">
          <label>Date</label>
          <input type="date" value={form.interaction_date} onChange={onField("interaction_date")} />
        </div>
        <div className="field">
          <label>Time</label>
          <input type="time" value={form.interaction_time} onChange={onField("interaction_time")} />
        </div>
      </div>

      <div className="field">
        <label>Attendees</label>
        <input
          type="text"
          placeholder="Enter names or search... (comma separated)"
          value={form.attendees.join(", ")}
          onChange={onListField("attendees")}
        />
      </div>

      <div className="field">
        <label>Topics Discussed</label>
        <textarea
          placeholder="Enter key discussion points..."
          value={form.topics_discussed}
          onChange={onField("topics_discussed")}
        />
      </div>

      <div className="field">
        <label>Materials Shared</label>
        <input
          type="text"
          placeholder="e.g. OncoBoost Phase III PDF (comma separated)"
          value={form.materials_shared.join(", ")}
          onChange={onListField("materials_shared")}
        />
      </div>

      <div className="field">
        <label>Samples Distributed</label>
        <input
          type="text"
          placeholder="e.g. OncoBoost 50mg x10 (comma separated)"
          value={form.samples_distributed.map((s) => (typeof s === "string" ? s : `${s.name} x${s.qty}`)).join(", ")}
          onChange={(e) => {
            const items = e.target.value
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean)
              .map((s) => ({ name: s, qty: 1 }));
            dispatch(updateField({ field: "samples_distributed", value: items }));
          }}
        />
      </div>

      <div className="field">
        <label>Observed / Inferred HCP Sentiment</label>
        <div className="sentiment-group">
          {SENTIMENTS.map((s) => (
            <label key={s} className="sentiment-option" style={{ marginBottom: 0 }}>
              <input
                type="radio"
                name="sentiment"
                checked={form.sentiment === s}
                onChange={() => dispatch(updateField({ field: "sentiment", value: s }))}
              />
              {s}
            </label>
          ))}
        </div>
      </div>

      <div className="field">
        <label>Outcomes</label>
        <textarea
          placeholder="Key outcomes or agreements..."
          value={form.outcomes}
          onChange={onField("outcomes")}
        />
      </div>

      <div className="field">
        <label>Follow-up Actions</label>
        <textarea
          placeholder="Enter next steps or tasks..."
          value={form.follow_up_actions}
          onChange={onField("follow_up_actions")}
        />
      </div>

      {form.ai_suggested_followups.length > 0 && (
        <div className="suggested-followups">
          <strong>AI Suggested Follow-ups</strong>
          <ul>
            {form.ai_suggested_followups.map((f, idx) => (
              <li key={idx}>{f}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="form-actions">
        <button
          type="button"
          className="btn btn-secondary"
          onClick={() => dispatch(resetForm())}
        >
          Clear
        </button>
        <button type="submit" className="btn btn-primary" disabled={status === "loading" || !form.hcp_id}>
          {status === "loading" ? "Saving..." : "Log Interaction"}
        </button>
      </div>
    </form>
  );
}
