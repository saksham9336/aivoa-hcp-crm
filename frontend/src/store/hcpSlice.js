import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import api from "../api";

export const searchHCPs = createAsyncThunk("hcp/search", async (query) => {
  const { data } = await api.get("/api/hcps", { params: { search: query } });
  return data;
});

export const createHCP = createAsyncThunk("hcp/create", async (payload) => {
  const { data } = await api.post("/api/hcps", payload);
  return data;
});

const hcpSlice = createSlice({
  name: "hcp",
  initialState: {
    results: [],
    status: "idle",
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(searchHCPs.pending, (state) => {
        state.status = "loading";
      })
      .addCase(searchHCPs.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.results = action.payload;
      });
  },
});

export default hcpSlice.reducer;