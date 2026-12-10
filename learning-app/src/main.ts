import { createApp } from "vue";
import App from "./Root.vue";
import { router } from "./router";
import "./styles.css";
import "./styles/code-lab.css";
import "./styles/knowledge.css";
import "./styles/page-tabs.css";
import "katex/dist/katex.min.css";
createApp(App).use(router).mount("#app");
