# changan-engine · 唐长安108坊

AI 驱动的古代城市自动化生成引擎。**Minecraft Java/Paper 是第一输出平台，而非核心数据模型。**

## 当前阶段：M0-PoC

第一版仅使用原创的 **D_SYNTHETIC_FIXTURE** 合成数据，在 256×256 米范围内自动生成地形、道路、围墙、坊门和参数化院落，并导出 Sponge Schematic v3 与 PNG 俯视图。**不宣称任何测试数据是唐代历史测绘结果。**

全部建筑由程序生成；不人工放置方块。原型先验证确定性、空间边界、NBT 格式、瓦片导出和测试，再对接单独的 Paper/WorldEdit 测试服。正式服务器不作修改。

## 开发

需要 Python 3.10+，推荐 3.12。

```bash
python -m pip install -e '.[test]'
python -m pytest -q
python -m changan_engine --output build/poc --data-version 3700
```

DataVersion 3700 仅对应 Minecraft Java 1.20.4 的**离线测试值**。上线前需读取现有 Paper 服务端真实版本并选择对应 DataVersion，验证 WordEdit/FAWE 实际导入兼容性。

生成产物位于 `build/poc/`，含 `full.schem`、16 个瓦片、`preview.png`、`city.json`、`manifest.json`。**完整 .schem 的空气块在粘贴时可能清除目标区域原有方块，只能在隔离测试世界使用。**

## 治理

- 1 方块 = 1 米为拟定项目尺度；历史基准年份尚未确定。
- 原始史料、估测与纯合成测试资料必须分级；禁止把 AI 推测当考古事实。
- 核心模型以语义几何与米制坐标为准；Minecraft 块 ID 仅存在导出适配器中。
- GPU/硬件规模按真实基准测试逐步决定，不作事先上限。
- 第三方素材、研究数据、生成模型和源代码许可证单独审计。

[Notion 项目文档](https://app.notion.com/p/4449e605ccf881329f2ac9eff8a71866) · [Drive 资料目录](https://drive.google.com/drive/folders/1nDqYtZzZrJ2Cu4ls_sy7OfGrAgzTl8wS)

本项目新写代码拟采用 Apache-2.0（待 LICENSE 文件提交）。