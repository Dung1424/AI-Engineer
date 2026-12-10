<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { EditorView, basicSetup } from "codemirror";
import { EditorState, Compartment } from "@codemirror/state";
import { keymap } from "@codemirror/view";
import { indentWithTab } from "@codemirror/commands";
import { python } from "@codemirror/lang-python";
import { javascript } from "@codemirror/lang-javascript";
import { html } from "@codemirror/lang-html";
import { css } from "@codemirror/lang-css";
import { sql } from "@codemirror/lang-sql";
import { json } from "@codemirror/lang-json";
import type { Language } from "../../services/runner";
const props = defineProps<{
  modelValue: string;
  language: Language;
  label: string;
}>();
const emit = defineEmits<{ "update:modelValue": [value: string]; run: [] }>();
const container = ref<HTMLElement>();
let editor: EditorView | undefined;
const language = new Compartment();
function syntax() {
  return props.language === "python"
    ? python()
    : props.language === "javascript" || props.language === "typescript"
      ? javascript({ typescript: props.language === "typescript" })
      : props.language === "html"
        ? html()
        : props.language === "css"
          ? css()
          : props.language === "sql"
            ? sql()
            : props.language === "json"
              ? json()
              : [];
}
onMounted(() => {
  editor = new EditorView({
    parent: container.value,
    state: EditorState.create({
      doc: props.modelValue,
      extensions: [
        basicSetup,
        language.of(syntax()),
        keymap.of([
          {
            key: "Mod-Enter",
            run: () => {
              emit("run");
              return true;
            },
          },
          indentWithTab,
        ]),
        EditorView.contentAttributes.of({
          "aria-label": props.label,
          "aria-multiline": "true",
          spellcheck: "false",
        }),
        EditorView.updateListener.of((update) => {
          if (update.docChanged)
            emit("update:modelValue", update.state.doc.toString());
        }),
        EditorView.theme({
          "&": { fontSize: "13px", backgroundColor: "#fafbfd" },
          ".cm-content": {
            fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
            padding: "17px 0",
            minHeight: "280px",
          },
          ".cm-scroller": {
            overflow: "auto",
            maxHeight: "580px",
            lineHeight: "1.8",
          },
          ".cm-gutters": {
            background: "#f1f4f8",
            color: "#8a9bb3",
            borderRight: "1px solid #e2e8f0",
            paddingRight: "7px",
          },
          ".cm-activeLine": { background: "#edf3ff66" },
          ".cm-activeLineGutter": { background: "#e7eef9" },
          "&.cm-focused": { outline: "none" },
          ".cm-cursor": { borderLeftColor: "#527bc7" },
        }),
      ],
    }),
  });
});
watch(
  () => props.modelValue,
  (value) => {
    if (editor && value !== editor.state.doc.toString())
      editor.dispatch({
        changes: { from: 0, to: editor.state.doc.length, insert: value },
      });
  },
);
watch(
  () => props.language,
  () => {
    editor?.dispatch({ effects: language.reconfigure(syntax()) });
  },
);
onBeforeUnmount(() => editor?.destroy());
</script>
<template><div ref="container" class="lab-editor" /></template>
