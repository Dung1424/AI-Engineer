import { createApp } from "vue";
import App from "./App.vue";
import { router } from "./router";
import "./styles.css";
import "./commerce.css";
import "./styles/theme.css";
import "./styles/storefront.css";
import "./styles/workspace.css";
import "./styles/chat.css";

createApp(App).use(router).mount("#app");
