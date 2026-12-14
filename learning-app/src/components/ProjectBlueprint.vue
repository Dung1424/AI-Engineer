<script setup lang="ts">
import { computed } from "vue";
import type { ProjectBlueprint } from "../types/project-blueprint";
import { readerPath } from "../services/content";
import ProjectDiagram from "./ProjectDiagram.vue";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{ blueprint: ProjectBlueprint }>();
const architecture = computed(() => props.blueprint.architecture);
const relative = (path: string) =>
  path.replace(`projects/${props.blueprint.projectId}/`, "");
const shortPath = (path: string) =>
  relative(path).replace("backend/src/support_chat/", "");
const filename = (path: string) => path.split("/").pop();
</script>

<template>
  <section
    v-if="architecture"
    class="explorer-content project-blueprint"
    aria-label="Kiến trúc và code hiện tại"
  >
    <header class="blueprint-heading">
      <div>
        <span class="explorer-label">TỪ CÁC THÀNH PHẦN ĐẾN TỪNG LỚP CODE</span>
        <h2>Kiến trúc dự án Mây Support</h2>
      </div>
      <RouterLink
        class="blueprint-document"
        :to="readerPath(blueprint.sourcePath)"
      >
        <AppIcon name="BookOpen" :size="17" />Kế hoạch bản
        {{ blueprint.revision }}<AppIcon name="ArrowUpRight" :size="15" />
      </RouterLink>
    </header>

    <section
      class="architecture-section"
      aria-labelledby="architecture-overview"
    >
      <h3 id="architecture-overview">1. Kiến trúc tổng thể</h3>
      <p>{{ architecture.introduction }}</p>
      <ProjectDiagram :definition="architecture.diagram" />
      <div
        class="blueprint-table-scroll architecture-table"
        role="region"
        aria-label="Các thành phần của dự án"
        tabindex="0"
      >
        <table>
          <thead>
            <tr>
              <th scope="col">Thành phần</th>
              <th scope="col">Công nghệ</th>
              <th scope="col">Trách nhiệm</th>
              <th scope="col">Nằm ở đâu?</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in architecture.components" :key="item.name">
              <th scope="row">{{ item.name }}</th>
              <td>{{ item.technology }}</td>
              <td>{{ item.responsibility }}</td>
              <td>{{ item.location }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="architecture-section" aria-labelledby="architecture-code">
      <h3 id="architecture-code">2. Cấu trúc code</h3>
      <p>
        Hai thư mục chính là frontend/ và backend/. Bên trong, code được chia
        theo loại trách nhiệm để biết một phần việc nên đặt ở đâu.
      </p>
      <section
        v-for="group in architecture.folders"
        :key="group.title"
        class="architecture-group"
      >
        <h4>{{ group.title }}</h4>
        <p>{{ group.description }}</p>
        <div
          class="blueprint-table-scroll architecture-table"
          role="region"
          :aria-label="group.title"
          tabindex="0"
        >
          <table>
            <thead>
              <tr>
                <th scope="col">Thư mục hoặc file</th>
                <th scope="col">Chứa gì, chịu trách nhiệm gì?</th>
                <th scope="col">Mở một file ví dụ</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="entry in group.entries" :key="entry.path">
                <th scope="row">
                  <code>{{ entry.path }}</code>
                </th>
                <td>{{ entry.responsibility }}</td>
                <td>
                  <RouterLink :to="readerPath(entry.examplePath)"
                    ><code>{{ filename(entry.examplePath) }}</code></RouterLink
                  >
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <p class="architecture-note">
        domain/ định nghĩa dữ liệu nghiệp vụ và hợp đồng giữa các lớp. Các model
        ánh xạ sang bảng database nằm ở repositories/models.py.
      </p>
    </section>

    <section
      class="architecture-section"
      aria-labelledby="architecture-classes"
    >
      <h3 id="architecture-classes">3. Các lớp và quan hệ phụ thuộc</h3>
      <p>
        Mũi tên A → B nghĩa là A sử dụng B. Ví dụ ChatService dùng
        TurnRepository để quản lý dữ liệu lượt chat; BoundedChatProvider dùng
        SupportClassifier để hiểu yêu cầu. Đây là quan hệ giữa các thành phần
        trong code.
      </p>
      <ProjectDiagram :definition="blueprint.diagram" />
      <p class="architecture-note">
        Cột “Loại” giúp phân biệt lớp xử lý, kiểu dữ liệu, hàm và module.
        create_app là hàm lắp ghép; DialogueState là kiểu dữ liệu;
        dialogue_context là module gồm các hàm quản lý ngữ cảnh.
      </p>
      <section
        v-for="group in architecture.groups"
        :key="group.title"
        class="architecture-group architecture-class-group"
      >
        <h4>{{ group.title }}</h4>
        <p>{{ group.description }}</p>
        <div
          class="blueprint-table-scroll architecture-table"
          role="region"
          :aria-label="group.title"
          tabindex="0"
        >
          <table>
            <thead>
              <tr>
                <th scope="col">Tên và loại</th>
                <th scope="col">Trách nhiệm</th>
                <th scope="col">Dùng thành phần nào?</th>
                <th scope="col">File code</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="unit in group.units" :key="unit.name">
                <th scope="row">
                  <code>{{ unit.name }}</code
                  ><small class="architecture-unit-kind">{{ unit.kind }}</small>
                </th>
                <td>{{ unit.responsibility }}</td>
                <td>
                  <ul>
                    <li v-for="dependency in unit.dependsOn" :key="dependency">
                      {{ dependency }}
                    </li>
                  </ul>
                </td>
                <td>
                  <RouterLink :to="readerPath(unit.file)"
                    ><code>{{ shortPath(unit.file) }}</code></RouterLink
                  >
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <div class="blueprint-composition">
        <AppIcon name="Workflow" :size="20" />
        <div>
          <h4>Nơi lắp ghép: main.py</h4>
          <p>
            create_app tạo các đối tượng và truyền dependency qua hàm khởi tạo.
            Ví dụ nó truyền TurnRepository vào ChatService, PolicyRepository vào
            PolicyService. Một số thành phần bên trong bot như
            validator/renderer được BoundedChatProvider tạo trong hàm khởi tạo.
          </p>
          <RouterLink
            :to="
              readerPath(
                `projects/${blueprint.projectId}/backend/src/support_chat/main.py`,
              )
            "
            >Mở main.py<AppIcon name="ArrowUpRight" :size="15"
          /></RouterLink>
        </div>
      </div>
    </section>

    <details class="architecture-reference">
      <summary>Tra cứu đầy đủ file, ranh giới và phần demo/prototype</summary>
      <p>
        DemoProvider, StoreTools, ToolExecutor và ChatOrchestrator được giữ để
        demo/thử nghiệm. Đường cloudflare/ollama hiện tại trong create_app dùng
        BoundedChatProvider.
      </p>
      <section
        v-for="layer in blueprint.layers"
        :key="layer.id"
        class="architecture-reference-layer"
      >
        <h4>{{ layer.name }}</h4>
        <p>{{ layer.role }}</p>
        <p><strong>Ranh giới:</strong> {{ layer.boundary }}</p>
        <ul>
          <li v-for="file in layer.files" :key="file.path">
            <RouterLink v-if="file.available" :to="readerPath(file.path)"
              ><code>{{ relative(file.path) }}</code></RouterLink
            >
            <code v-else>{{ relative(file.path) }} — chưa có</code>
            <p>{{ file.note }}</p>
          </li>
        </ul>
      </section>
    </details>
  </section>
  <section
    v-else
    class="explorer-content project-blueprint"
    aria-label="Kiến trúc và code hiện tại"
  >
    <ProjectDiagram :definition="blueprint.diagram" />
  </section>
</template>
