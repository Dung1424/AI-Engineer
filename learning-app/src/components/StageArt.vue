<script setup lang="ts">
defineProps<{ variant: number }>();
</script>
<template>
  <svg
    v-if="variant === 1"
    viewBox="0 0 170 104"
    fill="none"
    aria-hidden="true"
  >
    <rect
      x="29"
      y="13"
      width="112"
      height="77"
      rx="11"
      fill="currentColor"
      opacity=".07"
    />
    <rect
      x="41"
      y="24"
      width="111"
      height="72"
      rx="9"
      fill="var(--art-bg,#eef4ff)"
      stroke="currentColor"
      opacity=".95"
    />
    <path d="M41 44h111" stroke="currentColor" opacity=".2" />
    <circle cx="52" cy="34" r="2" fill="currentColor" opacity=".5" />
    <circle cx="60" cy="34" r="2" fill="currentColor" opacity=".3" />
    <path
      d="m64 59-8 7 8 7m20-14 8 7-8 7m-13 5 6-24"
      stroke="currentColor"
      stroke-width="2.5"
      stroke-linecap="round"
      stroke-linejoin="round"
    />
    <path
      d="M106 62h28m-28 9h18"
      stroke="currentColor"
      stroke-width="3"
      stroke-linecap="round"
      opacity=".25"
    />
  </svg>
  <svg
    v-else-if="variant === 2"
    viewBox="0 0 170 104"
    fill="none"
    aria-hidden="true"
  >
    <path d="M30 88h116M43 93V17" stroke="currentColor" opacity=".25" />
    <path
      d="M48 81c14 0 15-42 34-42s21 33 35 33 17-17 26-41"
      stroke="currentColor"
      stroke-width="2.5"
      stroke-linecap="round"
    />
    <circle
      cx="82"
      cy="39"
      r="6"
      fill="var(--art-bg,#f4edff)"
      stroke="currentColor"
      stroke-width="2"
    />
    <rect
      x="96"
      y="13"
      width="49"
      height="25"
      rx="7"
      fill="currentColor"
      opacity=".09"
    />
    <text
      x="105"
      y="30"
      fill="currentColor"
      font-family="Georgia,serif"
      font-size="17"
    >
      Σ x²
    </text>
    <path d="M56 20h19m-10-9v18" stroke="currentColor" opacity=".35" />
  </svg>
  <svg
    v-else-if="variant === 3"
    viewBox="0 0 170 104"
    fill="none"
    aria-hidden="true"
  >
    <path d="M30 86h120M37 86V20" stroke="currentColor" opacity=".25" />
    <path
      d="m45 77 96-51"
      stroke="currentColor"
      stroke-width="2.4"
      stroke-linecap="round"
    />
    <g fill="currentColor" opacity=".5">
      <circle cx="51" cy="71" r="4" />
      <circle cx="69" cy="54" r="4" />
      <circle cx="84" cy="62" r="4" />
      <circle cx="93" cy="42" r="4" />
      <circle cx="111" cy="38" r="4" />
      <circle cx="133" cy="35" r="4" />
      <circle cx="123" cy="49" r="3" />
    </g>
    <rect
      x="101"
      y="63"
      width="42"
      height="28"
      rx="7"
      fill="var(--art-bg,#eafaF5)"
      stroke="currentColor"
      opacity=".8"
    />
    <path
      d="m111 79 7-6 6 3 9-7"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
    />
  </svg>
  <svg
    v-else-if="variant === 4"
    viewBox="0 0 170 104"
    fill="none"
    aria-hidden="true"
  >
    <g stroke="currentColor" opacity=".25">
      <path
        d="m40 28 42-8 42 15M40 28l42 24 42-17M40 28l42 56 42-49M40 75l42-55 42 15M40 75l42-23 42-17M40 75l42 9 42-49M82 20l42 39m-42-7 42 7m-42 25 42-25"
      />
    </g>
    <g fill="var(--art-bg,#fff2e7)" stroke="currentColor" stroke-width="2">
      <circle cx="40" cy="28" r="7" />
      <circle cx="40" cy="75" r="7" />
      <circle cx="82" cy="20" r="7" />
      <circle cx="82" cy="52" r="7" />
      <circle cx="82" cy="84" r="7" />
      <circle cx="124" cy="35" r="7" />
      <circle cx="124" cy="59" r="7" />
    </g>
  </svg>
  <svg
    v-else-if="variant === 5"
    viewBox="0 0 170 104"
    fill="none"
    aria-hidden="true"
  >
    <rect
      x="34"
      y="15"
      width="57"
      height="70"
      rx="8"
      fill="currentColor"
      opacity=".07"
    />
    <rect
      x="44"
      y="23"
      width="55"
      height="70"
      rx="8"
      fill="var(--art-bg,#eff0ff)"
      stroke="currentColor"
    />
    <path
      d="M55 40h30M55 50h24M55 60h30M55 70h19"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
      opacity=".35"
    />
    <path
      d="M103 45h18v27"
      stroke="currentColor"
      stroke-dasharray="3 3"
      opacity=".5"
    />
    <rect
      x="94"
      y="66"
      width="51"
      height="27"
      rx="9"
      fill="var(--art-bg,#eff0ff)"
      stroke="currentColor"
    />
    <path
      d="m116 70 3 7 7 3-7 2-3 7-2-7-7-2 7-3 2-7Z"
      fill="currentColor"
      opacity=".65"
    />
  </svg>
  <svg
    v-else-if="variant === 6"
    viewBox="0 0 170 104"
    fill="none"
    aria-hidden="true"
  >
    <path
      d="M51 33h32v39h33M83 33h33"
      stroke="currentColor"
      stroke-width="2"
      opacity=".4"
    />
    <rect
      x="25"
      y="22"
      width="36"
      height="24"
      rx="7"
      fill="var(--art-bg,#fff0f4)"
      stroke="currentColor"
    />
    <rect
      x="111"
      y="22"
      width="36"
      height="24"
      rx="7"
      fill="var(--art-bg,#fff0f4)"
      stroke="currentColor"
    />
    <rect
      x="111"
      y="60"
      width="36"
      height="24"
      rx="7"
      fill="var(--art-bg,#fff0f4)"
      stroke="currentColor"
    />
    <path
      d="m37 34 4 4 7-9m75 5 4 4 7-9m-11 43 4 4 7-9"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
      stroke-linejoin="round"
    />
  </svg>
  <svg v-else viewBox="0 0 170 104" fill="none" aria-hidden="true">
    <rect
      x="28"
      y="20"
      width="48"
      height="64"
      rx="9"
      fill="var(--art-bg,#e7f8f1)"
      stroke="currentColor"
    />
    <path
      d="M38 36h28M38 48h20M38 60h24"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
      opacity=".35"
    />
    <circle cx="42" cy="72" r="3" fill="currentColor" opacity=".75" />
    <circle cx="52" cy="72" r="3" fill="currentColor" opacity=".35" />
    <path
      d="M76 52h24m-7-7 7 7-7 7"
      stroke="currentColor"
      stroke-width="2.2"
      stroke-linecap="round"
      stroke-linejoin="round"
      opacity=".65"
    />
    <rect
      x="104"
      y="24"
      width="42"
      height="56"
      rx="9"
      fill="var(--art-bg,#e7f8f1)"
      stroke="currentColor"
    />
    <path
      d="m114 62 7-10 6 5 9-13"
      stroke="currentColor"
      stroke-width="2.3"
      stroke-linecap="round"
      stroke-linejoin="round"
    />
    <circle cx="136" cy="44" r="3" fill="currentColor" />
  </svg>
</template>
