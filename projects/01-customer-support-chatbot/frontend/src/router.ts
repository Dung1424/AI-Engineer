import { createRouter, createWebHistory, type RouterHistory } from "vue-router";
import { initializeAuth, user } from "./services/auth";
import AuthView from "./views/auth/AuthView.vue";
import AccountView from "./views/auth/AccountView.vue";
import ShopView from "./views/shop/ShopView.vue";
import CartView from "./views/shop/CartView.vue";
import CheckoutView from "./views/shop/CheckoutView.vue";
import OrdersView from "./views/shop/OrdersView.vue";
import AdminLayout from "./views/admin/AdminLayout.vue";
import ProductsView from "./views/admin/ProductsView.vue";
import AdminOrdersView from "./views/admin/OrdersView.vue";
import PoliciesView from "./views/admin/PoliciesView.vue";
import SupportView from "./views/staff/SupportView.vue";

export function buildRouter(history: RouterHistory = createWebHistory()) {
  const router = createRouter({
    history,
    routes: [
      { path: "/", redirect: "/shop" },
      { path: "/login", component: AuthView },
      { path: "/register", component: AuthView, props: { register: true } },
      { path: "/shop", component: ShopView, meta: { public: true } },
      { path: "/shop/:id", component: ShopView, meta: { public: true } },
      { path: "/cart", component: CartView, meta: { public: true } },
      {
        path: "/checkout",
        component: CheckoutView,
        meta: { role: "customer" },
      },
      { path: "/orders", component: OrdersView, meta: { role: "customer" } },
      {
        path: "/orders/:code",
        component: OrdersView,
        meta: { role: "customer" },
      },
      { path: "/chat", component: ShopView, meta: { role: "customer" } },
      { path: "/account", component: AccountView },
      { path: "/staff", component: SupportView, meta: { support: true } },
      {
        path: "/admin",
        component: AdminLayout,
        meta: { role: "admin" },
        redirect: "/admin/products",
        children: [
          { path: "products", component: ProductsView },
          { path: "orders", component: AdminOrdersView },
          { path: "policies", component: PoliciesView },
        ],
      },
      { path: "/:pathMatch(.*)*", redirect: "/" },
    ],
  });
  router.beforeEach(async (to) => {
    await initializeAuth();
    const guestRoute = ["/login", "/register"].includes(to.path);
    if (!user.value) {
      if (!guestRoute && !to.meta.public)
        return { path: "/login", query: { returnTo: to.fullPath } };
      return;
    }
    const home =
      user.value.role === "admin"
        ? "/admin/products"
        : user.value.role === "staff"
          ? "/staff"
          : "/shop";
    if (guestRoute || to.path === "/account") return home;
    if (to.meta.support && !["staff", "admin"].includes(user.value.role))
      return home;
    if (to.meta.role && to.meta.role !== user.value.role) return home;
    if (to.meta.public && user.value.role !== "customer") return home;
    if (to.path === "/chat")
      return { path: "/shop", query: { ...to.query, support: "open" } };
  });
  return router;
}
export const router = buildRouter();
