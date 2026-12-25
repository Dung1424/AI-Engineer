<script setup lang="ts">
import { computed } from "vue";
import { useCatalog, useLearning } from "../context";
import { readerPath } from "../services/content";
import AppIcon from "../components/AppIcon.vue";
import CourseCard from "../components/CourseCard.vue";
const catalog = useCatalog(),
  learning = useLearning();
const resumeDocument = computed(() =>
  learning.documentMap.get(learning.resume.value)!,
);
const resumeCourse = computed(() =>
  catalog.courses.find(
    (course) => course.id === resumeDocument.value.courseId,
  )!,
);
const percent = computed(() =>
  Math.round((learning.completed.value.size / catalog.stats.lessons) * 100),
);
const shortcuts = [
  {
    title: "Chuẩn bị môi trường",
    detail: "Bắt đầu từ Python và venv",
    icon: "Terminal",
    path: "01-python-and-data/00-setup/README.md",
  },
  {
    title: "Ôn lại nền tảng toán",
    detail: "Tìm điểm bắt đầu phù hợp",
    icon: "Sigma",
    path: "02-math-for-ai/FOUNDATIONS.md",
  },
  {
    title: "Từ điển khái niệm",
    detail: "Tra cứu khi gặp từ mới",
    icon: "BookOpen",
    path: "docs/GLOSSARY.md",
  },
];
</script>
<template>
  <div class="page home-page">
    <div class="page-intro">
      <div>
        <p class="eyebrow">KHÔNG GIAN HỌC AI CỦA BẠN</p>
        <h1>Mỗi ngày, tiến thêm một bước<span class="heading-dot">.</span></h1>
        <p>Một lộ trình rõ ràng để đi từ nền tảng tới xây dựng ứng dụng AI.</p>
      </div>
      <span class="quiet-badge"
        ><span class="status-dot"></span> Học theo nhịp của bạn</span
      >
    </div>
    <section class="journey-hero">
      <div class="hero-copy">
        <span class="hero-eyebrow"
          ><AppIcon name="Sparkles" :size="15" /> TỪ DÒNG CODE ĐẦU TIÊN ĐẾN SẢN
          PHẨM AI</span
        >
        <h2>Hiểu từ gốc.<br />Tự tay xây điều mới.</h2>
        <p>
          Không chỉ đọc và ghi nhớ. Học từng khái niệm nhỏ,<br
            class="desktop-break"
          />
          làm ví dụ và hiểu vì sao nó hoạt động.
        </p>
        <RouterLink
          :to="readerPath(learning.resume.value)"
          class="primary-button"
          >{{
            learning.state.value.lastLesson
              ? "Tiếp tục học"
              : "Bắt đầu hành trình"
          }}<AppIcon name="ArrowRight" :size="17" /></RouterLink
        ><span class="hero-caption"
          ><AppIcon name="CheckCircle2" :size="14" />
          {{ catalog.courses.length }} chặng nền tảng <i></i>
          {{ catalog.stats.lessons }} bài học chính <i></i> Thực hành từng
          bước</span
        >
      </div>
      <div class="hero-art" aria-hidden="true">
        <div class="hero-orbit orbit-one"></div>
        <div class="hero-orbit orbit-two"></div>
        <span class="orbit-star star-one">✦</span
        ><span class="orbit-star star-two">✧</span>
        <div class="art-float float-code">
          <span class="floating-icon"><AppIcon name="Code2" :size="24" /></span>
          <div><b>Ý tưởng nhỏ</b><span>Viết thành dòng code</span></div>
          <span class="mini-check"><AppIcon name="Check" :size="13" /></span>
        </div>
        <div class="art-book">
          <div class="book-top">
            <span>AI</span><AppIcon name="Sparkles" :size="22" />
          </div>
          <strong>ĐỌC.<br />HIỂU.<br />LÀM.</strong>
          <div class="book-bottom">
            <span>CHẶNG TIẾP THEO</span><span>↗</span>
          </div>
        </div>
        <div class="art-float float-progress">
          <span class="floating-icon peach"
            ><AppIcon name="Lightbulb" :size="21"
          /></span>
          <div>
            <b>Một chút mỗi ngày</b><span>Kiến thức sẽ nối thành đường</span>
          </div>
        </div>
      </div>
    </section>
    <section class="overview-strip" aria-label="Tổng quan tiến độ">
      <div class="overview-progress">
        <div class="progress-ring" :style="{ '--progress': percent + '%' }">
          <span>{{ percent }}<small>%</small></span>
        </div>
        <div>
          <span class="eyebrow">HÀNH TRÌNH CỦA BẠN</span
          ><strong
            >{{ learning.completed.value.size }}
            <span>/ {{ catalog.stats.lessons }} bài đã hoàn thành</span></strong
          ><small>Bạn tự đánh dấu sau khi đã hiểu và thực hành.</small>
        </div>
      </div>
      <span class="strip-divider"></span
      ><RouterLink :to="readerPath(learning.resume.value)" class="resume-link"
        ><span class="resume-icon"><AppIcon name="Play" :size="18" /></span
        ><span
          ><small
            >{{
              learning.state.value.lastLesson
                ? "HỌC TIẾP TỪ LẦN TRƯỚC"
                : "ĐIỂM BẮT ĐẦU GỢI Ý"
            }}
            · CHẶNG {{ resumeCourse.number }}</small
          ><strong>{{ resumeDocument.title }}</strong></span
        ><AppIcon name="ArrowRight" :size="19"
      /></RouterLink>
    </section>
    <section id="learning-path" class="path-section">
      <div class="section-heading">
        <div>
          <h2>Lộ trình học của bạn <span class="count-badge">{{ catalog.courses.length }} chặng</span></h2>
          <p>Nền tảng trước, ứng dụng sau. Bạn luôn có thể quay lại để ôn.</p>
        </div>
        <span class="section-caption"
          ><AppIcon name="Map" :size="16" /> Theo thứ tự gợi ý</span
        >
      </div>
      <div class="course-grid">
        <CourseCard
          v-for="course in catalog.courses"
          :key="course.id"
          :course="course"
        />
      </div>
    </section>
    <section class="learning-bottom">
      <div class="study-rhythm">
        <span class="eyebrow">HỌC MỘT BÀI NHƯ THẾ NÀO?</span>
        <h2>Nhỏ thôi, nhưng hiểu thật.</h2>
        <div class="rhythm-steps">
          <div>
            <span>01</span><strong>Đọc & hiểu</strong>
            <p>Liên hệ khái niệm với một ví dụ cụ thể.</p>
          </div>
          <div>
            <span>02</span><strong>Tự tay làm</strong>
            <p>Đoán kết quả, chạy code rồi thử thay đổi.</p>
          </div>
          <div>
            <span>03</span><strong>Giải thích lại</strong>
            <p>Tự kiểm tra trước khi mở lời giải.</p>
          </div>
        </div>
      </div>
      <div class="quick-links">
        <span class="eyebrow">CÓ THỂ BẠN CẦN</span
        ><RouterLink
          v-for="item in shortcuts"
          :key="item.path"
          :to="readerPath(item.path)"
          ><span class="quick-icon"
            ><AppIcon :name="item.icon" :size="18" /></span
          ><span
            ><strong>{{ item.title }}</strong
            ><small>{{ item.detail }}</small></span
          ><AppIcon name="ArrowUpRight" :size="16"
        /></RouterLink>
      </div>
    </section>
  </div>
</template>
