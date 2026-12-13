import { watch, type Ref } from "vue";

// Chỉ theo tin mới khi người đọc đang ở cuối; polling không giành vị trí cuộn.
export function useChatScroll(
  container: Ref<HTMLElement | undefined>,
  conversationId: () => string | undefined,
  messageCount: () => number | undefined,
  pending: () => boolean = () => false,
  visible: () => boolean = () => true,
) {
  let followLatest = true;

  function onScroll() {
    if (!visible()) return;
    const element = container.value;
    if (element)
      followLatest =
        element.scrollHeight - element.clientHeight - element.scrollTop <= 32;
  }

  watch(
    [conversationId, messageCount, pending, container, visible],
    ([id], [previousId]) => {
      if (!id || id !== previousId) followLatest = true;
      if (!visible()) return;
      const element = container.value;
      if (id && element && followLatest)
        element.scrollTo({ top: element.scrollHeight, behavior: "auto" });
    },
    { flush: "post" },
  );

  return { onScroll };
}
