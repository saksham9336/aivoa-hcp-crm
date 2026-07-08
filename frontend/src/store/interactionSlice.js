import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import api from "../api";

const initialFormState = {
  hcp_id: "",
  hcp_name: "",
  interaction_type: "Meeting",
  interaction_date: new Date().toISOString().slice(0, 10),
  interaction_time: new Date().toTimeString().slice(0, 5),
  attendees: [],
  topics_discussed: "",
  materials_shared: [],
  samples_distributed: [],
  sentiment: "Neutral",
  outcomes: "",
  follow_up_actions: "",
  ai_suggested_followups: [],
};

// Submit the structured form to the backend
export const submitInteraction = createAsyncThunk(
  "interaction/submit",
  async (_, { getState }) => {
    const { interaction } = getState();
    const payload = {
      hcp_id: interaction.form.hcp_id,
      interaction_type: interaction.form.interaction_type,
      interaction_date: `${interaction.form.interaction_date}T${interaction.form.interaction_time}:00`,
      attendees: interaction.form.attendees,
      topics_discussed: interaction.form.topics_discussed,
      materials_shared: interaction.form.materials_shared,
      samples_distributed: interaction.form.samples_distributed,
      sentiment: interaction.form.sentiment,
      outcomes: interaction.form.outcomes,
      follow_up_actions: interaction.form.follow_up_actions,
    };
    const { data } = await api.post("/api/interactions", payload);
    return data;
  }
);

export const editInteraction = createAsyncThunk(
  "interaction/edit",
  async ({ interactionId, updates }) => {
    const { data } = await api.patch(`/api/interactions/${interactionId}`, updates);
    return data;
  }
);

const interactionSlice = createSlice({
  name: "interaction",
  initialState: {
    form: initialFormState,
    lastSaved: null,
    status: "idle", // idle | loading | succeeded | failed
    error: null,
  },
  reducers: {
    updateField: (state, action) => {
      const { field, value } = action.payload;
      state.form[field] = value;
    },
    // Used by the chat panel to hydrate the structured form from what the agent extracted
    hydrateFromAgent: (state, action) => {
      state.form = { ...state.form, ...action.payload };
    },
    resetForm: (state) => {
      state.form = initialFormState;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitInteraction.pending, (state) => {
        state.status = "loading";
      })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.lastSaved = action.payload;
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message;
      })
      .addCase(editInteraction.fulfilled, (state, action) => {
        state.lastSaved = action.payload;
      });
  },
});

export const { updateField, hydrateFromAgent, resetForm } = interactionSlice.actions;
export default interactionSlice.reducer;
