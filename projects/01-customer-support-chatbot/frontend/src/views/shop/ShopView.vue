<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { RouterLink, useRoute } from "vue-router";
import StoreNav from "../../components/StoreNav.vue";
import AppIcon from "../../components/AppIcon.vue";
import { commerce, money, type Product } from "../../services/commerce";
import { useCart } from "../../composables/useCart";
const route = useRoute();
const cart = useCart();
const products = ref<Product[]>([]);
const selected = ref<Product | null>(null);
const total = ref(0);
const offset = ref(0);
const loading = ref(true);
const error = ref("");
const added = ref("");
let generation = 0;
async function load() {
  const token = ++generation;
  loading.value = true;
  error.value = "";
  selected.value = null;
  try {
    if (route.params.id) {
      const result = await commerce.product(String(route.params.id));
      if (token === generation) selected.value = result;
    } else {
      const result = await commerce.products(offset.value);
      if (token === generation) {
        products.value = result.items;
        total.value = result.total;
      }
    }
  } catch (cause) {
    if (token === generation)
      error.value =
        cause instanceof Error ? cause.message : "Chưa tải được sản phẩm.";
  } finally {
    if (token === generation) loading.value = false;
  }
}
function add(product: Product) {
  cart.add(product);
  added.value = product.name;
}
function openSupport() {
  window.dispatchEvent(new Event("support-widget-open"));
}
watch(() => route.params.id, load);
onMounted(load);
</script>
<template>
  <div class="commerce-page">
    <StoreNav />
    <main class="store-content">
      <div v-if="error" class="commerce-alert" role="alert">
        {{ error }} <button @click="load">Thử lại</button>
      </div>
      <p v-if="loading" class="empty-card" role="status">Đang mở cửa hàng…</p>
      <template v-else-if="selected">
        <RouterLink class="back-link" to="/shop">← Trở lại cửa hàng</RouterLink>
        <section class="product-detail">
          <div class="product-art">
            <img
              v-if="selected.image_url"
              :src="selected.image_url"
              :alt="selected.name"
              referrerpolicy="no-referrer"
            /><span v-else>mây</span>
          </div>
          <div>
            <p class="eyebrow">MÂY ESSENTIALS</p>
            <h1>{{ selected.name }}</h1>
            <p class="product-description">{{ selected.description }}</p>
            <strong class="detail-price">{{
              money(selected.price_vnd)
            }}</strong>
            <button
              class="primary-button"
              :disabled="!!cart.pending.value"
              @click="add(selected)"
            >
              Thêm vào giỏ hàng
            </button>
            <p class="muted">Giao hàng 30.000đ · Miễn phí từ 500.000đ</p>
          </div>
        </section>
      </template>
      <template v-else-if="!error">
        <section class="shop-hero">
          <div class="hero-copy">
            <span class="hero-label"
              ><span></span> MÂY · EVERYDAY ESSENTIALS</span
            >
            <h1>Những điều nhỏ.<br /><em>Niềm vui vừa đủ.</em></h1>
            <p>
              Đồ dùng giản dị, được chọn với sự chăm chút.<br />Cùng Mây làm
              ngày thường trở nên dễ chịu hơn.
            </p>
            <div class="hero-actions">
              <a href="#collection" class="primary-button"
                >Khám phá bộ sưu tập <AppIcon name="right" :size="17" /></a
              ><span>Giản dị. Hữu ích. Thật gần gũi.</span>
            </div>
          </div>
          <div class="hero-art" aria-hidden="true">
            <span class="hero-art-word">everyday.</span>
            <div class="hero-orbit"></div>
            <img
              class="hero-main-product"
              src="/products/product-1.svg"
              alt=""
            />
            <div class="hero-product-note">
              <span class="hero-note-icon"
                ><AppIcon name="leaf" :size="20"
              /></span>
              <div>
                <strong>Mang theo chút dịu dàng</strong
                ><span>Những món đồ cho ngày thường.</span>
              </div>
            </div>
            <div class="hero-companion">
              <img src="/products/product-2.svg" alt="" /><span
                >Một ngụm ấm.<br />Một ngày vui.</span
              >
            </div>
          </div>
        </section>
        <div class="shop-benefits">
          <span
            ><AppIcon name="leaf" :size="20" /><span
              ><strong>Thiết kế giản dị</strong
              ><small>Dễ dùng, dễ yêu mỗi ngày</small></span
            ></span
          >
          <span
            ><AppIcon name="truck" :size="20" /><span
              ><strong>Miễn phí giao hàng</strong
              ><small>Cho đơn hàng từ 500.000đ</small></span
            ></span
          >
          <span
            ><AppIcon name="headphones" :size="20" /><span
              ><strong>Mây luôn lắng nghe</strong
              ><small>Chat với Mây ngay khi bạn cần</small></span
            ></span
          >
        </div>
        <section id="collection">
          <div class="section-heading">
            <div>
              <p class="eyebrow">DÀNH CHO NGÀY CỦA BẠN</p>
              <h2>Bộ sưu tập của Mây</h2>
              <p class="section-description">
                Một vài món nhỏ, thêm dễ chịu cho ngày thường.
              </p>
            </div>
            <span class="collection-count"
              >{{ total }} sản phẩm <AppIcon name="grid" :size="15"
            /></span>
          </div>
          <div v-if="products.length" class="product-grid">
            <article
              v-for="product in products"
              :key="product.id"
              class="product-card"
            >
              <RouterLink :to="`/shop/${product.id}`" class="product-art"
                ><span class="product-series">MÂY ESSENTIALS</span
                ><span class="product-view"
                  ><AppIcon name="right" :size="17" /></span
                ><img
                  v-if="product.image_url"
                  :src="product.image_url"
                  :alt="product.name"
                  loading="lazy"
                  referrerpolicy="no-referrer"
                /><span v-else>mây</span></RouterLink
              >
              <div class="product-card-body">
                <RouterLink :to="`/shop/${product.id}`"
                  ><h3>{{ product.name }}</h3></RouterLink
                >
                <p>{{ product.description }}</p>
                <div>
                  <strong>{{ money(product.price_vnd) }}</strong><button
                    class="add-product"
                    :disabled="!!cart.pending.value"
                    :aria-label="`Thêm ${product.name} vào giỏ`"
                    @click="add(product)"
                  >
                    <AppIcon name="plus" :size="19" />
                  </button>
                </div>
              </div>
            </article>
          </div>
          <p v-else class="empty-card">
            Cửa hàng đang chuẩn bị bộ sưu tập mới. Bạn quay lại sau nhé.
          </p>
          <div v-if="total > 12" class="pagination">
            <button
              :disabled="offset === 0"
              @click="
                offset -= 12;
                load();
              "
            >
              ← Trước</button
            ><span
              >{{ offset + 1 }}–{{ Math.min(offset + 12, total) }} /
              {{ total }}</span
            ><button
              :disabled="offset + 12 >= total"
              @click="
                offset += 12;
                load();
              "
            >
              Sau →
            </button>
          </div>
        </section>
        <section class="shop-help">
          <div>
            <p class="eyebrow">MÂY LUÔN Ở ĐÂY</p>
            <h2>Cần một chút hỗ trợ?</h2>
            <p>Hỏi về chính sách, tra đơn hoặc nhờ nhân viên giúp bạn.</p>
          </div>
          <button class="outline-button" @click="openSupport">
            <AppIcon name="chat" :size="18" />Trò chuyện với Mây <span>↗</span>
          </button>
        </section>
      </template>
      <p v-if="added" class="cart-toast" role="status">
        Đã thêm {{ added }}. <RouterLink to="/cart">Xem giỏ hàng →</RouterLink
        ><button aria-label="Đóng thông báo" @click="added = ''">×</button>
      </p>
      <footer class="store-footer">
        <div>
          <span class="store-wordmark">mây</span>
          <p>Đồ nhỏ, niềm vui lớn.</p>
        </div>
        <span
          >Cửa hàng thực hành<br /><small
            >Thanh toán không thu tiền thật.</small
          ></span
        >
      </footer>
    </main>
  </div>
</template>
