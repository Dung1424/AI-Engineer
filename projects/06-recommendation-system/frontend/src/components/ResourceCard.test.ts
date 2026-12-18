import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import ResourceCard from "./ResourceCard.vue";
import type { Item, Recommendation } from "../types";

const item: Item = {
  id: "python-basics",
  title: "<script>example</script>",
  description: "<img src=x onerror=alert(1)>",
  body: "Nguồn",
  category: "python",
  category_label: "Python",
  tags: ["cơ bản"],
  minutes: 25,
  level: "Cơ bản",
};

const result: Recommendation = {
  item_id: item.id,
  rank: 1,
  score: 0.25,
  is_cold_item: true,
  reason: "Nội dung gần với nguồn bạn đã xem.",
  components: { content: 0.5, collaborative: 0, popular: 0 },
  contributions: { content: 0.25, collaborative: 0, popular: 0 },
  evidence: {
    content: null,
    collaborative: null,
    community_users: 0,
    cold_item_adaptive: true,
  },
};

const props = () => ({
  item,
  state: { item_id: item.id, views: 0, liked: false, hidden: false },
  result,
  weights: { content: 0.5, collaborative: 0, popular: 0 },
  disabled: false,
});

describe("Thẻ tài nguyên", () => {
  it("escape nội dung nguồn, hiện nhãn Cold-item và điểm không phải xác suất", () => {
    const wrapper = mount(ResourceCard, { props: props() });
    expect(wrapper.find("script").exists()).toBe(false);
    expect(wrapper.find("img").exists()).toBe(false);
    expect(wrapper.text()).toContain("0.250");
    expect(wrapper.text()).toContain("COLD-ITEM");
    expect(wrapper.text()).toContain("không phải xác suất");
    expect(wrapper.text()).toContain("<script>example</script>");
  });

  it("đọc và thích là hai tín hiệu riêng", async () => {
    const wrapper = mount(ResourceCard, { props: props() });
    await wrapper.get(".read-button").trigger("click");
    expect(wrapper.emitted("open")?.[0]?.[0]).toEqual(item);
    expect(wrapper.emitted("like")).toBeUndefined();
    await wrapper.get(".like-button").trigger("click");
    expect(wrapper.emitted("like")?.[0]?.[0]).toEqual(item);
  });

  it("thay nút ẩn bằng hiện lại và chặn khi đang ghi", async () => {
    const wrapper = mount(ResourceCard, { props: props() });
    await wrapper.setProps({
      state: { ...props().state, hidden: true },
      disabled: true,
    });
    expect(wrapper.get(".hide-button").attributes("aria-label")).toContain(
      "Hiện lại",
    );
    expect(wrapper.get(".like-button").attributes("disabled")).toBeDefined();
  });
});
