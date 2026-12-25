import { createRouter, createWebHistory } from "vue-router";
export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/",
      name: "home",
      component: () => import("./views/HomeView.vue"),
    },
    {
      path: "/learn/:courseId",
      name: "course",
      component: () => import("./views/CourseView.vue"),
    },
    {
      path: "/read/:path(.*)",
      name: "reader",
      component: () => import("./views/ReaderView.vue"),
    },
    {
      path: "/projects",
      name: "projects",
      component: () => import("./views/ProjectsView.vue"),
    },
    {
      path: "/projects/:projectId",
      name: "project",
      component: () => import("./views/ProjectDetailView.vue"),
    },
    {
      path: "/knowledge",
      name: "knowledge",
      component: () => import("./views/KnowledgeView.vue"),
    },
    {
      path: "/practice",
      name: "practice",
      component: () => import("./views/PracticeView.vue"),
    },
    {
      path: "/library",
      redirect: { path: "/knowledge", query: { tab: "files" } },
    },
    {
      path: "/notebook",
      name: "notebook",
      component: () => import("./views/NotebookView.vue"),
    },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
  scrollBehavior(to, from, saved) {
    if (saved) return saved;
    if (to.path === from.path && !to.hash) return false;
    if (to.hash)
      return {
        el: to.hash,
        top: /^0[1-7]-/.test(String(to.params.path ?? "")) ? 220 : 145,
      };
    return { top: 0 };
  },
});
