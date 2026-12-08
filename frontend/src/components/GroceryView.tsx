import { useState } from "react";
import { Check, Plus, Trash2 } from "lucide-react";
import { api } from "../api/client";
import {
  INGREDIENT_CATEGORIES,
  type CoupleSettings,
  type GroceryItem,
  type PartnerId,
} from "../types";

interface GroceryViewProps {
  items: GroceryItem[];
  settings: CoupleSettings;
  activePartner: PartnerId;
  onRefresh: () => Promise<void>;
}

export function GroceryView({
  items,
  settings,
  activePartner,
  onRefresh,
}: GroceryViewProps) {
  const [name, setName] = useState("");
  const [amount, setAmount] = useState("");
  const [category, setCategory] = useState<string>("채소·과일");
  const [adding, setAdding] = useState(false);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setAdding(true);
    try {
      await api.addGroceryItem({
        name: name.trim(),
        amount: amount.trim(),
        category,
        added_by: activePartner,
      });
      setName("");
      setAmount("");
      await onRefresh();
    } finally {
      setAdding(false);
    }
  };

  const handleToggle = async (item: GroceryItem) => {
    await api.updateGroceryItem(item.id, { checked: !item.checked });
    await onRefresh();
  };

  const handleDelete = async (id: number) => {
    await api.deleteGroceryItem(id);
    await onRefresh();
  };

  const handleClearChecked = async () => {
    await api.clearCheckedGrocery();
    await onRefresh();
  };

  const grouped = INGREDIENT_CATEGORIES.map((cat) => ({
    cat,
    rows: items.filter((i) => i.category === cat),
  })).filter((g) => g.rows.length > 0);

  const checkedCount = items.filter((i) => i.checked).length;

  return (
    <div className="panel-card">
      <div className="section-header" style={{ flexWrap: "wrap" }}>
        <div>
          <h2 className="modal-title">공유 장보기 리스트</h2>
          <p className="brand-sub">
            남은 항목 {items.length - checkedCount}개 · 완료 {checkedCount}개
          </p>
        </div>
        {checkedCount > 0 && (
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={handleClearChecked}
          >
            <Trash2 size={14} /> 완료 항목 비우기
          </button>
        )}
      </div>

      <form
        onSubmit={handleAdd}
        style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1.2fr auto", gap: 8, marginTop: 12 }}
      >
        <input
          className="input"
          placeholder="직접 추가 (예: 대파, 우유)"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <input
          className="input"
          placeholder="분량 (1단)"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
        />
        <select
          className="select"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
        >
          {INGREDIENT_CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <button type="submit" className="btn btn-primary" disabled={adding}>
          <Plus size={16} />
        </button>
      </form>

      {grouped.length === 0 ? (
        <div className="empty-state">
          장보기 리스트가 비어 있어요. 레시피 상세에서 재료를 한 번에 담거나 위에서 직접 추가해 보세요!
        </div>
      ) : (
        grouped.map(({ cat, rows }) => (
          <div key={cat} className="grocery-group">
            <h3 className="grocery-group-title">{cat}</h3>
            {rows.map((item) => (
              <div key={item.id} className={`grocery-row ${item.checked ? "checked" : ""}`}>
                <button
                  type="button"
                  onClick={() => handleToggle(item)}
                  style={{ display: "flex", alignItems: "center", gap: 10, flex: 1, textAlign: "left" }}
                >
                  <span
                    style={{
                      width: 22,
                      height: 22,
                      borderRadius: 6,
                      border: `2px solid ${item.checked ? "var(--sage)" : "var(--border)"}`,
                      background: item.checked ? "var(--sage)" : "transparent",
                      color: "#fff",
                      display: "grid",
                      placeItems: "center",
                      flexShrink: 0,
                    }}
                  >
                    {item.checked && <Check size={14} />}
                  </span>
                  <div>
                    <span className="grocery-name" style={{ fontWeight: 600 }}>
                      {item.name}
                    </span>
                    {item.amount && (
                      <span style={{ marginLeft: 8, color: "var(--accent)", fontWeight: 600, fontSize: "0.86rem" }}>
                        {item.amount}
                      </span>
                    )}
                    {item.recipe_title && (
                      <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                        {item.added_by === "partner_a"
                          ? settings.partner_a_emoji
                          : settings.partner_b_emoji}{" "}
                        {item.recipe_title}
                      </div>
                    )}
                  </div>
                </button>
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={() => handleDelete(item.id)}
                  aria-label="항목 삭제"
                >
                  <Trash2 size={15} />
                </button>
              </div>
            ))}
          </div>
        ))
      )}
    </div>
  );
}
