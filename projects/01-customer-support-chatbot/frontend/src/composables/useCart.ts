import { computed, ref, watch } from "vue";
import { user } from "../services/auth";
import {
  commerce,
  type CartLine,
  type Checkout,
  type Product,
} from "../services/commerce";

const lines = ref<CartLine[]>([]);
const pending = ref<Checkout | null>(null);
watch(
  () => user.value?.id,
  (id, previous) => {
    if (previous || !id) {
      lines.value = [];
      pending.value = null;
    }
  },
);
export function useCart() {
  const count = computed(() =>
    lines.value.reduce((sum, row) => sum + row.quantity, 0),
  );
  const subtotal = computed(() =>
    lines.value.reduce(
      (sum, row) => sum + row.product.price_vnd * row.quantity,
      0,
    ),
  );
  const shipping = computed(() =>
    subtotal.value >= 500000 || !count.value ? 0 : 30000,
  );
  const total = computed(() => subtotal.value + shipping.value);
  function add(product: Product) {
    if (pending.value || !product.active) return;
    const row = lines.value.find((row) => row.product.id === product.id);
    if (row) row.quantity = Math.min(99, row.quantity + 1);
    else if (lines.value.length < 30)
      lines.value.push({ product: { ...product }, quantity: 1 });
  }
  function quantity(id: string, value: number) {
    if (pending.value) return;
    const row = lines.value.find((row) => row.product.id === id);
    if (row && Number.isInteger(value))
      row.quantity = Math.max(1, Math.min(99, value));
  }
  function remove(id: string) {
    if (!pending.value)
      lines.value = lines.value.filter((row) => row.product.id !== id);
  }
  async function refresh() {
    const account = user.value?.id;
    const before = lines.value;
    const next = await Promise.all(
      lines.value.map(async (row) => {
        try {
          return {
            product: await commerce.product(row.product.id),
            quantity: row.quantity,
          };
        } catch (error) {
          if (
            error &&
            typeof error === "object" &&
            "code" in error &&
            error.code === "not_found"
          )
            return { ...row, product: { ...row.product, active: false } };
          throw error;
        }
      }),
    );
    if (account === user.value?.id && before === lines.value)
      lines.value = next;
  }
  function clear() {
    lines.value = [];
    pending.value = null;
  }
  return {
    lines,
    pending,
    count,
    subtotal,
    shipping,
    total,
    add,
    quantity,
    remove,
    refresh,
    clear,
  };
}
