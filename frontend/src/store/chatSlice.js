import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import api from "../api";

export const sendChatMessage = createAsyncThunk(
  "chat/send",
  async ({ sessionId, message }) => {
    const { data } = await api.post("/api/chat", { session_id: sessionId, message });
    return data;
  }
);

const chatSlice = createSlice({
  name: "chat",
  initialState: {
    sessionId: null,
    messages: [], // { role: 'user' | 'assistant', content: string }
    status: "idle",
    error: null,
  },
  reducers: {
    setSessionId: (state, action) => {
      state.sessionId = action.payload;
    },
    addUserMessage: (state, action) => {
      state.messages.push({ role: "user", content: action.payload });
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChatMessage.pending, (state) => {
        state.status = "loading";
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.messages.push({
          role: "assistant",
          content: action.payload.reply,
          toolCalls: action.payload.tool_calls,
        });
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message;
        state.messages.push({
          role: "assistant",
          content: "Sorry, something went wrong reaching the AI assistant.",
        });
      });
  },
});

export const { setSessionId, addUserMessage } = chatSlice.actions;
export default chatSlice.reducer;
