import { request } from "./api";

export interface Page<T> {
  items: T[];
  total: number;
}
export interface Product {
  id: string;
  name: string;
  description: string;
  image_url: string;
  price_vnd: number;
  active: boolean;
  revision: number;
}
export interface CartLine {
  product: Product;
  quantity: number;
}
export interface OrderLine {
  product_id: string;
  name: string;
  price_vnd: number;
  quantity: number;
}
export interface Order {
  code: string;
  customer_id: string | null;
  status: string;
  description: string;
  total_vnd: number | null;
  shipping_fee: number;
  fulfillment_status: string;
  payment_method: "cod" | "demo";
  payment_status: string;
  recipient_name: string;
  phone: string;
  address: string;
  expected_delivery: string;
  revision: number;
  created_at: string;
  updated_at: string;
  is_fixture: boolean;
  items: OrderLine[];
}
export interface Checkout {
  items: { product_id: string; quantity: number; price_vnd: number }[];
  recipient_name: string;
  phone: string;
  address: string;
  payment_method: "cod" | "demo";
  request_id: string;
}
export interface Section {
  id: string;
  title: string;
  content: string;
}
export interface PolicyVersion {
  id: string;
  number: number;
  title: string;
  sections: Section[];
  created_at: string;
}
export interface ManagedPolicy {
  code: string;
  revision: number;
  published_revision: number | null;
  history: PolicyVersion[];
}
export const money = (amount: number | null) =>
  amount === null
    ? "Chưa xác định"
    : new Intl.NumberFormat("vi-VN", {
        style: "currency",
        currency: "VND",
        maximumFractionDigits: 0,
      }).format(amount);
export const paymentLabel = (order: Order) =>
  order.payment_status === "simulated"
    ? "Mô phỏng thành công · không thu tiền thật"
    : "Chưa thanh toán · trả khi nhận hàng";
export const commerce = {
  products: (offset = 0, admin = false) =>
    request<Page<Product>>(
      `${admin ? "/admin" : ""}/products?offset=${offset}&limit=12`,
    ),
  product: (id: string) =>
    request<Product>(`/products/${encodeURIComponent(id)}`),
  saveProduct: (
    body: Omit<Product, "id" | "revision"> & { revision?: number },
    id?: string,
  ) =>
    request<Product>(
      id ? `/admin/products/${id}` : "/admin/products",
      id ? "PATCH" : "POST",
      body,
    ),
  checkout: (body: Checkout) => request<Order>("/orders", "POST", body),
  orders: (offset = 0, admin = false) =>
    request<Page<Order>>(
      `${admin ? "/admin" : ""}/orders?offset=${offset}&limit=12`,
    ),
  order: (code: string, admin = false) =>
    request<Order>(
      `${admin ? "/admin" : ""}/orders/${encodeURIComponent(code)}`,
    ),
  updateOrder: (
    order: Order,
    body: {
      fulfillment_status: string;
      expected_delivery: string;
      customer_id?: string;
    },
  ) =>
    request<Order>(`/admin/orders/${order.code}`, "PATCH", {
      revision: order.revision,
      ...body,
    }),
  createOrder: (body: Checkout & { customer_id: string }) =>
    request<Order>("/admin/orders", "POST", body),
  customers: (query = "", offset = 0) =>
    request<Page<{ id: string; email: string }>>(
      `/admin/customers?query=${encodeURIComponent(query)}&offset=${offset}&limit=20`,
    ),
  policies: () => request<{ items: ManagedPolicy[] }>("/admin/policies"),
  savePolicy: (
    body: {
      code: string;
      title: string;
      sections: Section[];
      revision?: number;
    },
    code?: string,
  ) =>
    request<ManagedPolicy>(
      code ? `/admin/policies/${code}` : "/admin/policies",
      code ? "PATCH" : "POST",
      body,
    ),
  publish: (policy: ManagedPolicy, number: number) =>
    request<ManagedPolicy>(`/admin/policies/${policy.code}/publish`, "POST", {
      revision: policy.revision,
      number,
    }),
};
