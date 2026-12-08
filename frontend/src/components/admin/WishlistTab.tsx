import React, { useEffect, useState } from "react";
import { ArrowDown, ArrowUp, Eye, EyeOff, Plus, Trash2 } from "lucide-react";
import { adminApi, ApiError } from "../../services/api";
import type { AdminWishlistItem } from "../../types/api";

interface WishlistTabProps {
  notify: (msg: string, isError?: boolean) => void;
}

export const WishlistTab: React.FC<WishlistTabProps> = ({ notify }) => {
  const [items, setItems] = useState<AdminWishlistItem[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({
    name: "",
    category: "Accessories",
    description: "",
    estimated_price: "",
    currency: "XAF",
    image_url: "",
    purchase_url: "",
    priority: "Medium",
  });

  const load = async () => {
    setLoading(true);
    try {
      const res = await adminApi.wishlist();
      setItems(res.items);
      setCategories(res.categories);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not load wishlist.", true);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const addItem = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await adminApi.createWishlistItem({
        name: form.name,
        category: form.category,
        description: form.description,
        estimated_price: form.estimated_price ? Number(form.estimated_price) : null,
        currency: form.currency || "XAF",
        image_url: form.image_url,
        purchase_url: form.purchase_url,
        priority: form.priority,
        is_visible: true,
      });
      setForm({
        name: "",
        category: "Accessories",
        description: "",
        estimated_price: "",
        currency: "XAF",
        image_url: "",
        purchase_url: "",
        priority: "Medium",
      });
      notify("Wishlist item added to Excel.");
      await load();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not add item.", true);
    }
  };

  const toggleVisible = async (item: AdminWishlistItem) => {
    try {
      await adminApi.updateWishlistItem(item.id, { is_visible: !item.is_visible });
      notify(item.is_visible ? "Item hidden from guests." : "Item is now visible.");
      await load();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Update failed.", true);
    }
  };

  const remove = async (item: AdminWishlistItem) => {
    try {
      await adminApi.deleteWishlistItem(item.id);
      notify(`Deleted "${item.name}".`);
      await load();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Delete failed.", true);
    }
  };

  const move = async (idx: number, dir: -1 | 1) => {
    const target = idx + dir;
    if (target < 0 || target >= items.length) return;
    const next = [...items];
    [next[idx], next[target]] = [next[target], next[idx]];
    setItems(next);
    try {
      await adminApi.reorderWishlist(next.map((i) => i.id));
      notify("Wishlist order saved.");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Reorder failed.", true);
      await load();
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      {/* Add Item Form */}
      <form
        onSubmit={addItem}
        className="space-y-3 rounded-2xl border border-[#C0C0C0]/55 bg-white p-5 text-xs shadow-sm lg:col-span-1"
      >
        <h3 className="font-display text-2xl font-semibold text-[#002366]">Add Wishlist Item</h3>
        <div>
          <label className="block font-semibold text-[#002366]">Item Name *</label>
          <input
            required
            type="text"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            placeholder="e.g. Sterling Silver Bracelet"
            className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-3 py-2"
          />
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label className="block font-semibold text-[#002366]">Category</label>
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-2.5 py-2"
            >
              {(categories.length ? categories : ["Fashion", "Beauty", "Accessories", "Electronics", "Experiences", "Books", "Other"]).map(
                (c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ),
              )}
            </select>
          </div>
          <div>
            <label className="block font-semibold text-[#002366]">Priority</label>
            <select
              value={form.priority}
              onChange={(e) => setForm({ ...form, priority: e.target.value })}
              className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-2.5 py-2"
            >
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>
        </div>
        <div className="grid grid-cols-3 gap-2">
          <div className="col-span-2">
            <label className="block font-semibold text-[#002366]">Estimated Price</label>
            <input
              type="number"
              min="0"
              step="any"
              value={form.estimated_price}
              onChange={(e) => setForm({ ...form, estimated_price: e.target.value })}
              placeholder="Optional"
              className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-3 py-2"
            />
          </div>
          <div>
            <label className="block font-semibold text-[#002366]">Currency</label>
            <input
              type="text"
              value={form.currency}
              onChange={(e) => setForm({ ...form, currency: e.target.value })}
              className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-2.5 py-2"
            />
          </div>
        </div>
        <div>
          <label className="block font-semibold text-[#002366]">Description</label>
          <textarea
            rows={2}
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-3 py-2"
          />
        </div>
        <div>
          <label className="block font-semibold text-[#002366]">Image URL (https://)</label>
          <input
            type="url"
            value={form.image_url}
            onChange={(e) => setForm({ ...form, image_url: e.target.value })}
            placeholder="https://..."
            className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-3 py-2"
          />
        </div>
        <div>
          <label className="block font-semibold text-[#002366]">Purchase Link (https://)</label>
          <input
            type="url"
            value={form.purchase_url}
            onChange={(e) => setForm({ ...form, purchase_url: e.target.value })}
            placeholder="https://..."
            className="mt-1 w-full rounded-lg border border-[#C0C0C0] px-3 py-2"
          />
        </div>
        <button
          type="submit"
          className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#002366] py-2.5 font-semibold text-white hover:bg-[#0F52BA]"
        >
          <Plus className="h-4 w-4" />
          <span>Add to Wishlist</span>
        </button>
      </form>

      {/* Existing Items */}
      <div className="space-y-3 lg:col-span-2">
        {loading ? (
          <p className="text-sm text-[#07162F]/60">Loading wishlist...</p>
        ) : items.length === 0 ? (
          <div className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-10 text-center text-sm text-[#07162F]/60">
            No wishlist items yet. Add your first item on the left.
          </div>
        ) : (
          items.map((item, idx) => (
            <div
              key={item.id}
              className={`flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#C0C0C0]/55 bg-white p-4 shadow-sm ${
                !item.is_visible ? "opacity-60" : ""
              }`}
            >
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-[#002366]">{item.name}</span>
                  <span className="rounded-full bg-[#E7EBF2] px-2 py-0.5 text-[10px] font-semibold text-[#002366]">
                    {item.category}
                  </span>
                  <span className="rounded-full border border-[#C0C0C0] px-2 py-0.5 text-[10px] text-[#07162F]/70">
                    {item.priority}
                  </span>
                  {!item.is_visible && (
                    <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                      Hidden
                    </span>
                  )}
                </div>
                {item.description && (
                  <p className="mt-1 text-xs text-[#07162F]/70">{item.description}</p>
                )}
                {item.estimated_price !== null && (
                  <p className="mt-1 text-xs font-semibold text-[#0F52BA]">
                    {new Intl.NumberFormat("en-US").format(item.estimated_price)} {item.currency}
                  </p>
                )}
              </div>

              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  disabled={idx === 0}
                  onClick={() => move(idx, -1)}
                  title="Move up"
                  className="rounded-lg border border-[#C0C0C0] p-1.5 disabled:opacity-35"
                >
                  <ArrowUp className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  disabled={idx === items.length - 1}
                  onClick={() => move(idx, 1)}
                  title="Move down"
                  className="rounded-lg border border-[#C0C0C0] p-1.5 disabled:opacity-35"
                >
                  <ArrowDown className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => toggleVisible(item)}
                  title={item.is_visible ? "Hide" : "Show"}
                  className="rounded-lg border border-[#C0C0C0] p-1.5 text-[#002366]"
                >
                  {item.is_visible ? <Eye className="h-3.5 w-3.5" /> : <EyeOff className="h-3.5 w-3.5" />}
                </button>
                <button
                  type="button"
                  onClick={() => remove(item)}
                  title="Delete"
                  className="rounded-lg border border-red-200 p-1.5 text-red-600 hover:bg-red-50"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
