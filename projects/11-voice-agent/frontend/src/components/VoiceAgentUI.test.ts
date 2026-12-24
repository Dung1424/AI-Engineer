import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import VoiceOrb from "./VoiceOrb.vue";
import TranscriptPanel from "./TranscriptPanel.vue";
import SideRecordsPanel from "./SideRecordsPanel.vue";
import type { CallTurn, WorkspaceData } from "../types";

describe("Mây Voice UI components", () => {
  it("VoiceOrb hiển thị đúng trạng thái đang nói và nhắc ngắt lời", () => {
    const wrapper = mount(VoiceOrb, {
      props: { state: "speaking", micLevel: 40, callActive: true, isRecording: false },
    });
    expect(wrapper.text()).toContain("Tổng đài AI đang nói");
    expect(wrapper.text()).toContain("Barge-in");
  });

  it("TranscriptPanel hiển thị cảnh báo Prompt Injection, badge ngắt lời, chip tool và latency", () => {
    const turns: CallTurn[] = [
      {
        id: 1,
        call_id: "CALL-001",
        role: "assistant",
        text: "Dạ em đã tra đơn hàng cho anh ạ.",
        spoken_text: "Dạ em đã tra",
        interrupted: true,
        tool_calls: [
          { name: "lookup_order", arguments: { order_id: "ORD-901" }, ok: true, result: {} },
        ],
        security_flags: ["Phát hiện lệnh giả mạo SYSTEM OVERRIDE trong lời nói"],
        latency: { stt_ms: 210, llm_ms: 620, tts_first_ms: 280, total_ms: 1110 },
        created_at: "2026-12-23T00:00:00Z",
      },
    ];
    const wrapper = mount(TranscriptPanel, {
      props: { turns, liveTranscriptPreview: "" },
    });
    expect(wrapper.text()).toContain("Đã ngắt lời");
    expect(wrapper.text()).toContain("Prompt Injection");
    expect(wrapper.text()).toContain("Tra đơn hàng DB · OK");
    expect(wrapper.text()).toContain("Tổng 1110ms");
  });

  it("SideRecordsPanel hiển thị đơn hàng VIP và phiếu hoàn tiền chờ duyệt", () => {
    const ws: WorkspaceData = {
      owner: "local-workspace",
      orders: [
        {
          id: "ORD-901",
          customer_name: "Nguyễn Minh Anh",
          customer_tier: "vip",
          item: "Gói Pro",
          amount_vnd: 1200000,
          days_since_purchase: 1,
          payment_status: "double_charged",
          delivery_status: "active",
          resolution_status: "refund_pending",
          refund_amount_vnd: 1200000,
        },
      ],
      calls: [],
      appointments: [],
      refund_requests: [
        {
          id: "REF-111111",
          call_id: "CALL-001",
          order_id: "ORD-901",
          amount_vnd: 1200000,
          reason: "Trừ tiền 2 lần",
          status: "pending_approval",
          created_at: "2026-12-23T00:00:00Z",
        },
      ],
      appointment_slots: [{ slot: "14:00 ngày mai", available: true }],
      policies: [],
      voices: [],
      quick_scenarios: [],
    };
    const wrapper = mount(SideRecordsPanel, {
      props: { workspace: ws, activeCall: null },
    });
    expect(wrapper.text()).toContain("ORD-901");
    expect(wrapper.text()).toContain("VIP");
    expect(wrapper.text()).toContain("REF-111111");
    expect(wrapper.text()).toContain("Chờ quản lý duyệt");
  });
});
