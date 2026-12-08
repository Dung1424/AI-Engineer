<script setup lang="ts">
import type { Course } from "../types";
import { useLearning } from "../context";
import AppIcon from "./AppIcon.vue";
import StageArt from "./StageArt.vue";
defineProps<{ course: Course }>();
const learning = useLearning();
</script>
<template>
  <RouterLink
    :to="'/learn/' + course.id"
    class="course-card"
    :class="'tone-' + course.color"
    ><div class="course-card-visual">
      <div class="stage-chip">
        CHẶNG {{ String(course.number).padStart(2, "0") }}
      </div>
      <StageArt :variant="course.number" /><span class="visual-dot"></span>
    </div>
    <div class="course-card-body">
      <div class="course-card-heading">
        <h3>{{ course.title }}</h3>
        <span class="circle-arrow"
          ><AppIcon name="ArrowUpRight" :size="17"
        /></span>
      </div>
      <p>{{ course.description }}</p>
      <div class="course-tags">
        <span v-for="tag in course.tags" :key="tag">{{ tag }}</span>
      </div>
      <div class="card-divider"></div>
      <div class="course-card-meta">
        <span
          ><AppIcon name="BookOpen" :size="14" />{{
            course.lessonPaths.length
          }}
          bài học</span
        ><span><AppIcon name="Clock" :size="14" />{{ course.duration }}</span>
      </div>
      <div v-if="learning.courseProgress(course).count" class="card-progress">
        <div class="progress-track">
          <i
            :style="{ width: learning.courseProgress(course).percent + '%' }"
          ></i>
        </div>
        <span
          >{{ learning.courseProgress(course).count }}/{{
            course.lessonPaths.length
          }}</span
        >
      </div>
    </div></RouterLink
  >
</template>
