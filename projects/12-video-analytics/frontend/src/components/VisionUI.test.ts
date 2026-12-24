import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import EventTimelinePanel from "./EventTimelinePanel.vue";
import RoiCanvasEditor from "./RoiCanvasEditor.vue";
import type { AnalysisJob, VideoAsset } from "../types";

const sampleVideo: VideoAsset = {
  id: "VID-RETAIL-01",
  title: "Cửa hàng bán lẻ",
  description: "Mẫu kiểm thử",
  scenario_type: "retail",
  analytics_profile: "people",
  source_path: "/tmp/retail.mp4",
  poster_path: "/tmp/poster.jpg",
  poster_url: "/api/videos/VID-RETAIL-01/poster",
  media_url: "/api/videos/VID-RETAIL-01/media",
  width: 960,
  height: 540,
  fps: 15,
  duration_sec: 10,
  frame_count: 150,
  is_sample: true,
  created_at: "2026-12-24T00:00:00Z",
  rules: [
    {
      id: "RULE-1",
      video_id: "VID-RETAIL-01",
      name: "Quầy thu ngân",
      rule_type: "polygon_intrusion",
      points: [
        [0.6, 0.2],
        [0.9, 0.2],
        [0.9, 0.7],
      ],
      target_classes: ["person"],
      min_dwell_sec: 1.5,
      cooldown_sec: 4,
      color: "#ef4444",
      enabled: true,
      created_at: "2026-12-24T00:00:00Z",
    },
  ],
};

const sampleJob: AnalysisJob = {
  id: "JOB-TEST01",
  video_id: "VID-RETAIL-01",
  status: "completed",
  engine: "motion_tracker",
  target_fps: 6,
  confidence_threshold: 0.35,
  progress_pct: 100,
  frames_processed: 60,
  total_frames_sampled: 60,
  annotated_media_url: "/api/jobs/JOB-TEST01/media",
  metrics: { unique_tracks: 3, total_in: 2, total_out: 1, total_intrusions: 1 },
  timeline: [],
  summary_text: "Tóm tắt mẫu",
  summary_source: "deterministic",
  error_message: "",
  created_at: "2026-12-24T00:00:00Z",
  completed_at: "2026-12-24T00:00:05Z",
  events: [
    {
      id: "EVT-1",
      job_id: "JOB-TEST01",
      video_id: "VID-RETAIL-01",
      rule_id: "RULE-1",
      rule_name: "Quầy thu ngân",
      event_type: "zone_intrusion",
      severity: "high",
      track_id: 1,
      object_class: "person",
      confidence: 0.91,
      timestamp_sec: 4.5,
      frame_index: 68,
      dwell_sec: 2.1,
      snapshot_path: "/tmp/s.jpg",
      snapshot_url: "/api/events/EVT-1/snapshot",
      detail_text: "Cảnh báo xâm nhập Quầy thu ngân",
      created_at: "2026-12-24T00:00:05Z",
    },
  ],
  tracks: [
    {
      track_id: 1,
      object_class: "person",
      first_seen_sec: 0.5,
      last_seen_sec: 8.2,
      max_dwell_sec: 2.1,
      frames_seen: 45,
      peak_confidence: 0.91,
      crossed_directions: ["Cửa chính:in"],
    },
  ],
};

describe("Mây Vision UI components", () => {
  it("EventTimelinePanel hiển thị ảnh bằng chứng, phát sự kiện seek khi bấm và chuyển tab Đối tượng", async () => {
    const wrapper = mount(EventTimelinePanel, { props: { job: sampleJob } });
    expect(wrapper.text()).toContain("Xâm nhập vùng cấm");
    expect(wrapper.text()).toContain("4.5s");
    await wrapper.get(".event-card").trigger("click");
    expect(wrapper.emitted("seek")?.[0]).toEqual([4.5]);

    const tabs = wrapper.findAll(".side-tab");
    await tabs[1]!.trigger("click");
    expect(wrapper.text()).toContain("Track #1");
    expect(wrapper.text()).toContain("Cửa chính:in");
  });

  it("RoiCanvasEditor hiển thị luật hiện có và phát sự kiện delete-rule", async () => {
    const wrapper = mount(RoiCanvasEditor, {
      props: {
        video: sampleVideo,
        classes: [
          { id: "person", label: "Người" },
          { id: "car", label: "Ô tô" },
        ],
      },
    });
    expect(wrapper.text()).toContain("Quầy thu ngân");
    await wrapper.get(".btn-del-rule").trigger("click");
    expect(wrapper.emitted("delete-rule")?.[0]).toEqual(["RULE-1"]);
  });
});
