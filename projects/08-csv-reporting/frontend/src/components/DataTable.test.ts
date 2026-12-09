import { expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import { dataset } from "../testFixtures";
import DataTable from "./DataTable.vue";
it("Escape nội dung CSV, hiện ô trống và chuyển đúng trang", async () => {
  const d = dataset().dataset;
  const wrapper = mount(DataTable, {
    props: {
      columns: d.columns,
      rows: [{ record: 1, line: 2, cells: ["<script>alert(1)</script>", ""] }],
      total: 51,
      page: 1,
      disabled: false,
    },
  });
  expect(wrapper.find("script").exists()).toBe(false);
  expect(wrapper.text()).toContain("<script>alert(1)</script>");
  expect(wrapper.text()).toContain("Ô trống");
  await wrapper
    .findAll("button")
    .find((b) => b.text() === "Sau")!
    .trigger("click");
  expect(wrapper.emitted("page")).toEqual([[2]]);
  wrapper.unmount();
});
