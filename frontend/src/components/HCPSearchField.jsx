import React, { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { searchHCPs, createHCP } from "../store/hcpSlice";
import { updateField } from "../store/interactionSlice";

export default function HCPSearchField() {
  const dispatch = useDispatch();
  const results = useSelector((state) => state.hcp.results);
  const hcpName = useSelector((state) => state.interaction.form.hcp_name);
  const [open, setOpen] = useState(false);
  const [creating, setCreating] = useState(false);

  const handleChange = (e) => {
    const value = e.target.value;
    dispatch(updateField({ field: "hcp_name", value }));
    dispatch(updateField({ field: "hcp_id", value: "" }));
    if (value.length >= 2) {
      dispatch(searchHCPs(value));
      setOpen(true);
    } else {
      setOpen(false);
    }
  };

  const selectHCP = (hcp) => {
    dispatch(updateField({ field: "hcp_id", value: hcp.id }));
    dispatch(updateField({ field: "hcp_name", value: hcp.name }));
    setOpen(false);
  };

  const handleCreateNew = async () => {
    if (!hcpName.trim()) return;
    setCreating(true);
    try {
      const newHCP = await dispatch(createHCP({ name: hcpName.trim() })).unwrap();
      selectHCP(newHCP);
    } finally {
      setCreating(false);
    }
  };

  const exactMatch = results.some(
    (hcp) => hcp.name.toLowerCase() === hcpName.trim().toLowerCase()
  );

  return (
    <div className="field" style={{ position: "relative" }}>
      <label>HCP Name</label>
      <input
        type="text"
        placeholder="Search or select HCP..."
        value={hcpName}
        onChange={handleChange}
        onFocus={() => hcpName.length >= 2 && setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
      />
      {open && hcpName.trim().length >= 2 && (
        <div
          style={{
            position: "absolute",
            top: "100%",
            left: 0,
            right: 0,
            background: "#fff",
            border: "1px solid var(--color-border)",
            borderRadius: 6,
            marginTop: 4,
            zIndex: 10,
            maxHeight: 220,
            overflowY: "auto",
          }}
        >
          {results.map((hcp) => (
            <div
              key={hcp.id}
              onMouseDown={() => selectHCP(hcp)}
              style={{ padding: "8px 10px", cursor: "pointer", fontSize: 13 }}
            >
              {hcp.name} {hcp.specialty ? `— ${hcp.specialty}` : ""}
            </div>
          ))}
          {!exactMatch && (
            <div
              onMouseDown={handleCreateNew}
              style={{
                padding: "8px 10px",
                cursor: "pointer",
                fontSize: 13,
                color: "var(--color-primary)",
                fontWeight: 600,
                borderTop: results.length > 0 ? "1px solid var(--color-border)" : "none",
              }}
            >
              {creating ? "Adding..." : `+ Add new HCP "${hcpName.trim()}"`}
            </div>
          )}
        </div>
      )}
    </div>
  );
}