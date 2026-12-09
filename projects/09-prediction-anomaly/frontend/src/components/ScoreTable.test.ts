import { expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import ScoreTable from "./ScoreTable.vue";
import { rows } from "../testFixtures";
it("Đổi split và mode phát đủ hai tham số, giữ nhãn chưa biết và chọn nguồn", async () => {
  const source = rows();
  source.rows[0]!.incident = null;
  const wrapper = mount(ScoreTable, {
    props: { data: source, split: "test", mode: "all", disabled: false },
  });
  await wrapper.findAll("select")[0]!.setValue("validation");
  expect(wrapper.emitted("filter")).toEqual([["validation", "all"]]);
  await wrapper.findAll("select")[1]!.setValue("false_negatives");
  expect(wrapper.emitted("filter")?.[1]).toEqual(["test", "false_negatives"]);
  expect(wrapper.text()).toContain("Chưa có nhãn");
  await wrapper
    .findAll("button")
    .find((b) => b.text() === "Nạp đầu vào")!
    .trigger("click");
  expect(wrapper.emitted("use")?.[0]?.[0]).toEqual(source.rows[0]);
  wrapper.unmount();
});
