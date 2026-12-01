# 历史需求追踪矩阵

主任务书与旧版功能清单的验收条目均保留在此。较细实现可作为独立子项记录。历史描述保留原来源。

| ID | 阶段 | 来源 | 验收范围 | 状态 | 证据或限制 |
| --- | --- | --- | --- | --- | --- |
| A1-01 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:133](../PRINT_STUDIO_MASTER_PLAN.md) | 完善稳定元素 ID、父子坐标、图层及嵌套组、局部/页面坐标、仿射变换、旋转中心及锚点、固定尺寸和比例约束、对象样式继承与复用、母版页面、页眉页脚母版、页面属性继承 | partial | 锚点和对象母版已接通。嵌套组、样式继承及页面属性继承待实施。 |
| A1-02 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:134](../PRINT_STUDIO_MASTER_PLAN.md) | 独立控制元素锁定、隐藏、是否打印 | pending |  |
| A1-03 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:134](../PRINT_STUDIO_MASTER_PLAN.md) | 非破坏性裁切、遮罩及样式效果 | pending |  |
| A1-04 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:134](../PRINT_STUDIO_MASTER_PLAN.md) | 多对象混合属性显示 | pending |  |
| A1-05 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:135](../PRINT_STUDIO_MASTER_PLAN.md) | 全部新对象支持序列化、保存迁移、复制、跨页面粘贴、撤销重做、输出 | pending |  |
| A1-06 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:135](../PRINT_STUDIO_MASTER_PLAN.md) | 统一物理单位，不混淆 Qt 屏幕像素、设备 DPI 和文档尺寸 | pending |  |
| A2-01 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:139](../PRINT_STUDIO_MASTER_PLAN.md) | 完整系统字体选择器：枚举字体族/字形、搜索、收藏、预览、本地字体导入、缺失检测、回退链、Unicode、中文英文混排、组合字形、连字和双向文字 | pending |  |
| A2-02 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:139](../PRINT_STUDIO_MASTER_PLAN.md) | 检查字体嵌入许可，支持适用字体子集 | pending |  |
| A2-03 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:140](../PRINT_STUDIO_MASTER_PLAN.md) | 字符及段落级富文本：字号、字重、斜体、下划线、删除线、颜色、字符/词间距、行距、段距、首行及悬挂缩进、制表位、上下标、编号和多级列表、两端对齐、文本框内边距、自动换行、自动缩放、溢出报告、多栏及连续文本框、动态字段 | pending |  |
| A2-04 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:141](../PRINT_STUDIO_MASTER_PLAN.md) | 竖排文字、圆形/弧形/路径文字、文字环绕、文字描边、阴影、渐变、字符变形、转矢量轮廓 | pending |  |
| A2-05 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:141](../PRINT_STUDIO_MASTER_PLAN.md) | 优先保存普通 PDF 文本可搜索性与 Unicode 映射 | pending |  |
| A2-06 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:141](../PRINT_STUDIO_MASTER_PLAN.md) | 路径效果使用矢量轮廓时明确告知 | pending |  |
| A2-07 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:142](../PRINT_STUDIO_MASTER_PLAN.md) | 同一排版计算结果用于界面与输出 | pending |  |
| A2-08 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:142](../PRINT_STUDIO_MASTER_PLAN.md) | 测试字体回退、分页换行、可搜索文本、字体尺寸、混排和输出一致性 | pending |  |
| A2-09 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:142](../PRINT_STUDIO_MASTER_PLAN.md) | 避免现有 MuPDF 字形回退与 GUI 显示不匹配 | pending |  |
| A3-01 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:146](../PRINT_STUDIO_MASTER_PLAN.md) | 开放/闭合 Bézier 路径、节点及控制点编辑、平滑/尖角节点、增删节点、多子路径、参数化多边形及星形、布尔合并/相交/差集/排除、填充规则 | partial | 支持编辑 SVG 遮罩和贝塞尔路径及矢量布尔。更多绘制效果仍待实施。 |
| A3-02 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:147](../PRINT_STUDIO_MASTER_PLAN.md) | 任意支持的 SVG path、变换、多轮廓及反向遮罩 | pending |  |
| A3-03 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:147](../PRINT_STUDIO_MASTER_PLAN.md) | 尽可能保真导入并转换为可编辑对象，不支持的特性有明确保真嵌入或回退路径 | pending |  |
| A3-04 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:148](../PRINT_STUDIO_MASTER_PLAN.md) | 线性/径向渐变、描边粗细、端点、连接、虚线、元素阴影、透明度及可可靠输出的图层混合效果 | pending |  |
| A3-05 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:148](../PRINT_STUDIO_MASTER_PLAN.md) | 形状遮罩与图片局部裁切独立编辑 | pending |  |
| A3-06 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:149](../PRINT_STUDIO_MASTER_PLAN.md) | 预览、PDF、SVG 与栅格输出一致 | pending |  |
| A3-07 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:149](../PRINT_STUDIO_MASTER_PLAN.md) | 不得把所有矢量元素默认栅格化 | pending |  |
| A3-08 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:149](../PRINT_STUDIO_MASTER_PLAN.md) | 需要回退时仅局部处理，并记录原因 | pending |  |
| A4-01 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:153](../PRINT_STUDIO_MASTER_PLAN.md) | 直接编辑表格内容、行高列宽、行列增删复制、单元格合并拆分、富文本及图片、独立边框、背景、内边距、对齐、自动行高、表头样式、交替行色、跨页表格及重复表头、CSV/Excel 导入、动态字段绑定 | pending |  |
| A4-02 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:153](../PRINT_STUDIO_MASTER_PLAN.md) | 正确保留矢量线条与可搜索文字 | pending |  |
| A5-01 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:157](../PRINT_STUDIO_MASTER_PLAN.md) | 标尺拖出参考线、移动/精确输入/锁定/隐藏/删除 | partial | 可从标尺拖线、调整及锁定。多选吸附、间距指示待深化。 |
| A5-02 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:157](../PRINT_STUDIO_MASTER_PLAN.md) | 多选等距吸附、边缘/中心/角点/对称/页面中心/安全区/出血区吸附 | pending |  |
| A5-03 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:157](../PRINT_STUDIO_MASTER_PLAN.md) | 吸附阈值、Alt 临时关闭、实时尺寸间距、测距、角度吸附 | partial | 大型页选中对象代理通过 100 对象测试。增加性能量测，仍需视口和脏区优化。 |
| A5-04 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:158](../PRINT_STUDIO_MASTER_PLAN.md) | 自定义键盘步长、旋转中心、多选整体旋转缩放、批量属性及样式复制、对齐分布预览 | pending |  |
| A5-05 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:158](../PRINT_STUDIO_MASTER_PLAN.md) | 单次拖动作为一次撤销事务 | pending |  |
| A5-06 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:159](../PRINT_STUDIO_MASTER_PLAN.md) | 消除仅 24 个元素具备实时代理的局限：视口优先、空间索引、可见性判断、脏区域、局部图层重绘、多级代理、操作完成后异步高清刷新、取消过期任务、文档版本校验、内存配额 | pending |  |
| A5-07 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:159](../PRINT_STUDIO_MASTER_PLAN.md) | 复杂场景可降级但不可永久低质 | pending |  |
| A5-08 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:160](../PRINT_STUDIO_MASTER_PLAN.md) | 使用 24/100/500/1000 元素场景实测并记录交互耗时、渲染耗时及内存 | pending |  |
| A5-09 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:160](../PRINT_STUDIO_MASTER_PLAN.md) | 保持大型页面可编辑，避免全页同步重绘 | pending |  |
| A6-01 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:164](../PRINT_STUDIO_MASTER_PLAN.md) | 拖拽交换素材、拖动格线、独立行高列宽、合并/拆分/跨格、插入删除行列、单元格锁定、部分布局重排、格内实时裁切焦点、独立缩放旋转、空白格、素材重复、跨纸张拖放 | pending |  |
| A6-02 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:165](../PRINT_STUDIO_MASTER_PLAN.md) | 正反面不同合版规则、末页留白/居中/重复/补空/均匀分布、指定固定物理格位、起始格及禁用格、自定义顺序及排列路径示意 | pending |  |
| A6-03 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:166](../PRINT_STUDIO_MASTER_PLAN.md) | 保留现有快速参数式工作流 | pending |  |
| A6-04 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:166](../PRINT_STUDIO_MASTER_PLAN.md) | 自动生成内容可转自由编辑对象，避免编辑后再次计算无提示地覆盖用户调整 | pending |  |
| A7-01 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:170](../PRINT_STUDIO_MASTER_PLAN.md) | 按素材数量、比例、实际纸张生成候选，评分包括纸张数量、利用率、裁切损失、旋转数、保持顺序、裁切便利 | pending |  |
| A7-02 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:170](../PRINT_STUDIO_MASTER_PLAN.md) | 提供交互比较与选择 | pending |  |
| A7-03 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:171](../PRINT_STUDIO_MASTER_PLAN.md) | 锁定元素后继续二次装箱，每张纸独立多个占用区，矩形和多边形标记、精确碰撞及不可打印区避让 | pending |  |
| A7-04 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:171](../PRINT_STUDIO_MASTER_PLAN.md) | 复杂异形可明确采用保守外接区域而非声称精确装箱 | pending |  |
| A7-05 | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:172](../PRINT_STUDIO_MASTER_PLAN.md) | 数字/文字/SVG 轮廓照片拼图、复杂照片马赛克、本地主体辅助裁切，为 B 阶段专用工具复用 | pending |  |
| B1-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:184](../PRINT_STUDIO_MASTER_PLAN.md) | 保留网格、横纵拼接、九宫格、主副图、瀑布流、交错及拍立得 | pending |  |
| B1-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:184](../PRINT_STUDIO_MASTER_PLAN.md) | 增加蜂巢、圆形/椭圆/多边形/星形/爱心、文字及数字轮廓、自定义 SVG 遮罩、照片马赛克、杂志/胶片/故事板/时间轴、不规则自由拼贴、Justified Layout、跨页照片墙 | pending |  |
| B1-03 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:184](../PRINT_STUDIO_MASTER_PLAN.md) | 支持图片及单元格独立尺寸、边框、圆角、阴影、透明度、背景、填充模式、裁切焦点、说明文字、EXIF、日期/文件夹/标签分组、组标题、自动分页和联系表 | pending |  |
| B1-04 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:184](../PRINT_STUDIO_MASTER_PLAN.md) | 接入 A 阶段交互网格、布局候选评分及锁定重排 | pending |  |
| B2-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:188](../PRINT_STUDIO_MASTER_PLAN.md) | 封面、封底、书脊、扉页、目录、按日期/目录/标签分章、章节隔页与起始页、跨页大图及背景、跨页文字、装订区域分析、全局样式、可编辑布局、双页展开、阅读顺序及交互翻页、电子版与印刷版导出，一键转骑马钉或适合的书籍拼版 | pending |  |
| B2-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:188](../PRINT_STUDIO_MASTER_PLAN.md) | 可处理数百张照片，按需解码 | pending |  |
| B3-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:192](../PRINT_STUDIO_MASTER_PLAN.md) | 完善骑马钉、胶装、活页、锁线、分帖、左/右/顶部装订、对折、三折/Z 折/卷折、四折、十字折、多面板手风琴、自定义折叠顺序及不等宽面板 | pending |  |
| B3-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:192](../PRINT_STUDIO_MASTER_PLAN.md) | 独立封皮、内封、封面勒口、章节奇偶起始、特殊空白页、纸厚及爬移、书脊、混合纸种、页码/分帖索引 | pending |  |
| B3-03 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:192](../PRINT_STUDIO_MASTER_PLAN.md) | 阅读顺序重建、实际纸张正反预览、可交互翻页/折叠演示、分帖独立导出、重印特定纸张/面，生成打印、翻面、折叠及装订说明 | pending |  |
| B3-04 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:192](../PRINT_STUDIO_MASTER_PLAN.md) | 以页码关系和几何测试验证，复杂物理折法另需打样 | pending |  |
| B4-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:196](../PRINT_STUDIO_MASTER_PLAN.md) | 自动/手动分片、拖动分割线、不等分片、横竖独立重叠、单片微调、空白片跳过、坐标索引、拼接线、重叠预览、区域导出、重打及整体纸张利用率 | pending |  |
| B4-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:196](../PRINT_STUDIO_MASTER_PLAN.md) | 逆向拼接增加手动控制点、图像特征匹配/RANSAC、平移旋转透视、重叠融合、亮度/色彩匹配、接缝和自动裁切、不规则多分片、质量提示及手动修正 | partial | 已对已知位移拼片测试匹配及失败 · 仅相似变换配准，透视拼接、融合和控制点待做。 |
| B4-03 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:196](../PRINT_STUDIO_MASTER_PLAN.md) | 配准失败不得输出伪成功 | pending |  |
| B5-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:200](../PRINT_STUDIO_MASTER_PLAN.md) | 保留非破坏性参数栈，增加直方图、色阶、RGB 曲线、白平衡、高光阴影、色温色调、曝光 Gamma、独立通道、局部蒙版、锐化降噪、扫描去黑边、自动边缘、交互式四点透视、自由角旋转、纠偏、背景净化及不均匀光照校正、透明边缘、图像扩展、批量处理、EXIF 保留/清除、处理步骤排序及启停 | pending |  |
| B5-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:200](../PRINT_STUDIO_MASTER_PLAN.md) | 增加前后滑块、并排、放大及直方图对比 | pending |  |
| B6-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:204](../PRINT_STUDIO_MASTER_PLAN.md) | 本地人脸辅助、头顶/下巴/眼睛/肩部参考线、手动修正、尺寸及像素独立、清晰度及背景均匀度辅助检查、可选离线背景分割、替换颜色、发丝边缘处理、手动蒙版、多背景批量、电子版/打印版、混排及最大容量优化 | pending |  |
| B6-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:204](../PRINT_STUDIO_MASTER_PLAN.md) | 模型来源及许可证明确，可选安装，不默认下载，不修改人物身份特征，不承诺机构审核结果 | pending |  |
| B7-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:208](../PRINT_STUDIO_MASTER_PLAN.md) | 文档边缘、多照片检测分割、方向辅助、纠偏、透视、背景及阴影、空白页识别、证件正反合版、交错合并、手动修正、批量命名、多语言 OCR、OCR 预览及原图保留的可搜索 PDF、日期/来源/序号归档 | pending |  |
| B7-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:208](../PRINT_STUDIO_MASTER_PLAN.md) | 设备接口留给 D 阶段，软件处理可使用已导入扫描件测试 | pending |  |
| B8-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:212](../PRINT_STUDIO_MASTER_PLAN.md) | 年/月/周/日历、自定义起止日期、周起始日、周数、事件、课程表、倒计时、打卡、习惯追踪、日周月计划、时间轴、项目进度表、单词卡/闪卡/双面问答、错题集、试卷节纸、练字纸、米字/田字/英语格、横线/点阵/方格、坐标及对数坐标、五线谱、实验记录纸 | pending |  |
| B8-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:212](../PRINT_STUDIO_MASTER_PLAN.md) | 支持 CSV/XLSX/ICS 事件导入，正确处理闰年跨年及日期边界 | pending |  |
| B8-03 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:212](../PRINT_STUDIO_MASTER_PLAN.md) | 节日可配置，不硬编码未核实的未来安排 | pending |  |
| B9-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:216](../PRINT_STUDIO_MASTER_PLAN.md) | 可自定义规格的地址/档案/设备/资产/仓库/商品/实验样品标签、圆形异形标签、名片、明信片、贺卡、书签、邀请函、荣誉/纪念证书、桌牌胸牌、票券、信封信纸、签到表/登记表、自定义表格、双面卡片与标签、对应面及裁切/撕裁线 | pending |  |
| B9-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:216](../PRINT_STUDIO_MASTER_PLAN.md) | 扩展常见一维/二维条码，验证可识别性 | pending |  |
| B9-03 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:216](../PRINT_STUDIO_MASTER_PLAN.md) | 复用变量数据和模板、正反面对位 | pending |  |
| B10-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:220](../PRINT_STUDIO_MASTER_PLAN.md) | CD/DVD/蓝光盘面及自定义内外径、光盘圆形弧形文字、单碟双碟多碟盒、封面封底书脊同步、纸套、归档编号、目录树、文件索引及缩略图、大小日期数量、SHA-256 清单、容量分组（允许 4.7 GB 等自定义实际容量）、多文件夹归档、归档二维码、每组独立封面及标签 | pending |  |
| B10-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:220](../PRINT_STUDIO_MASTER_PLAN.md) | 默认只生成清单方案，不移动或删除源文件 | pending |  |
| B11-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:224](../PRINT_STUDIO_MASTER_PLAN.md) | 在已有科研组图基础上补充不规则跨格、批量匹配实验组和对照组（文件名/目录/映射表）、原图/预测/深度/掩膜/热力图等对照、自动 (a)(b)(c) 编号、图例及色标、交互局部放大、连接线、可编辑标注、物理比例尺、统一字体线宽、单/双栏及自定义版宽、300/600/1200 DPI、透明输出及矢量/位图混排 | pending |  |
| B11-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:224](../PRINT_STUDIO_MASTER_PLAN.md) | 默认不修改原始实验结果 | pending |  |
| B11-03 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:226](../PRINT_STUDIO_MASTER_PLAN.md) | 技术打印：PCB 1:1、设备面板、螺丝孔及开孔定位、标尺量角器、测量网格、棋盘格、ArUco、ChArUco、AprilTag、圆点标定板 | pending |  |
| B11-04 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:226](../PRINT_STUDIO_MASTER_PLAN.md) | 支持实际尺寸、字典/编号/间距/边框，使用独立测量或识别验证，不默认适应页面 | pending |  |
| B12-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:230](../PRINT_STUDIO_MASTER_PLAN.md) | 长方/正方盒、抽屉盒、天地盖、包装套、三角盒、文件袋、信封、光盘纸套、纸质支架、名片收纳、圆柱/圆锥、多面体、简单立体贺卡 | pending |  |
| B12-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:230](../PRINT_STUDIO_MASTER_PLAN.md) | 长宽高、内外尺寸、纸厚补偿、搭边、山折谷折、裁切、打孔、折角、出血、装饰、尺寸及组装说明 | pending |  |
| B12-03 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:230](../PRINT_STUDIO_MASTER_PLAN.md) | 可选旋转三维成品预览应由实际二维结构推导，几何正确优先，纸材打样另行记录 | pending |  |
| B13-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:234](../PRINT_STUDIO_MASTER_PLAN.md) | 多文件拖放缩略图合并、页码语法及奇偶/重复/倒序、按固定页数或多级书签拆分、可视化多级书签编辑及重定位、目录/页码、元数据、文本/图片/蒙版/附件提取、表单/注释显示及扁平化、密码及 AES 加密、无损/有损压缩、图像降采样、多档目标大小估算、压缩前后视觉差异及质量报告、批量多语言 OCR | pending |  |
| B13-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:234](../PRINT_STUDIO_MASTER_PLAN.md) | 保留 PDF 文字、矢量及字体 | pending |  |
| B13-03 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:234](../PRINT_STUDIO_MASTER_PLAN.md) | 结构操作不默认栅格化，无法保证目标大小时明确说明 | pending |  |
| B14-01 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:238](../PRINT_STUDIO_MASTER_PLAN.md) | 覆盖长截图分割、网页打印优化、热转印镜像、透明胶片、描图纸、文件封面和混合归档、多文档页面比较、批量统一图片说明、自定义二维码索引 | pending |  |
| B14-02 | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:238](../PRINT_STUDIO_MASTER_PLAN.md) | 优先使用已有通用功能与模板组合，避免重复实现 | pending |  |
| C1-01 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:250](../PRINT_STUDIO_MASTER_PLAN.md) | 文件夹树、多级分组、自定义标签、收藏、列表/网格/详细视图、缩略图尺寸、独立虚拟列表、异步缩略图及元数据、按类型/日期/大小/分辨率/色彩/EXIF/标签搜索、批量标记、内容哈希去重、缓存占用及配额、清理重建、批量重定位、同名及哈希匹配、原始位置、跨项目全局素材库 | pending |  |
| C1-02 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:251](../PRINT_STUDIO_MASTER_PLAN.md) | 素材引用/嵌入模式、可移植资源、去重、缺失恢复 | pending |  |
| C1-03 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:251](../PRINT_STUDIO_MASTER_PLAN.md) | 不默认复制、移动或删除用户原始文件 | pending |  |
| C1-04 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:252](../PRINT_STUDIO_MASTER_PLAN.md) | 导入图片（JPG/PNG/BMP/TIFF/GIF/WebP/SVG 及多帧）、HEIC/HEIF/AVIF/ICO/APNG、RAW（可选）、PDF、Office、RTF/ODT/TXT、HTML、Markdown、EPUB、ZIP/CBZ、剪贴板和文件夹 | pending |  |
| C1-05 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:252](../PRINT_STUDIO_MASTER_PLAN.md) | 支持自然排序、选页、拖放、过滤及批量转换 | pending |  |
| C1-06 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:253](../PRINT_STUDIO_MASTER_PLAN.md) | 优化离线 HTML/CSS、Markdown 表格代码及图片、EPUB 章节样式 | pending |  |
| C1-07 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:253](../PRINT_STUDIO_MASTER_PLAN.md) | 禁止默认执行脚本或拉取外部资源 | pending |  |
| C1-08 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:253](../PRINT_STUDIO_MASTER_PLAN.md) | Office 采用真实 LibreOffice/Windows COM 适配，检测能力及版本，转换缓存、错误定位、可选依赖隔离 | pending |  |
| C1-09 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:253](../PRINT_STUDIO_MASTER_PLAN.md) | 不声称完整保真而未测试 | pending |  |
| C2-01 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:257](../PRINT_STUDIO_MASTER_PLAN.md) | 内置/用户模板、分类及标签、搜索收藏最近使用、名称说明版本、自动真实缩略图、自定义封面、编辑复制更新重命名、模板包及批量导入导出、素材依赖打包、兼容及缺失检测、变量参数、锁定元素、模板继承派生、从页面/项目/工具配置/工作流创建、旧模板迁移 | pending |  |
| C2-02 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:257](../PRINT_STUDIO_MASTER_PLAN.md) | 增加覆盖全部主要场景的真实可编辑模板，不制造无意义颜色变体凑数量 | pending |  |
| C3-01 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:261](../PRINT_STUDIO_MASTER_PLAN.md) | CSV/XLSX/JSON，分页或虚拟表格编辑全部记录（解除前 250 条限制）、字段类型识别、重命名、筛选排序、字段映射管理及模板、受限表达式、字符串/日期/数字格式化、条件内容/样式/颜色/模板、空值及重复记录、图片路径匹配、条码校验、自动编号及每条份数 | partial | 第 5000 条编辑、筛选、最终 PDF 文字验证通过 · 类型推断、条件样式及字段映射仍待扩展 |
| C3-02 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:262](../PRINT_STUDIO_MASTER_PLAN.md) | 逐记录及分组预览、独立命名输出、变量目录、记录级失败重试及输出报告 | pending |  |
| C3-03 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:262](../PRINT_STUDIO_MASTER_PLAN.md) | 任意适用画布元素（富文本、表格、图片、条码等）均可绑定字段 | pending |  |
| C3-04 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:263](../PRINT_STUDIO_MASTER_PLAN.md) | 表达式使用安全解析，不执行任意 Python 或 shell | pending |  |
| C3-05 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:263](../PRINT_STUDIO_MASTER_PLAN.md) | 文件名清洗、路径约束、冲突策略，避免覆盖源文件 | pending |  |
| C4-01 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:267](../PRINT_STUDIO_MASTER_PLAN.md) | 保持旧 JSON 顺序式工作流兼容，增加节点画布、拖拽、端口类型、连线校验、搜索分类、参数面板、节点复制及组合、子工作流、缩放平移、单节点及逐步运行、中间结果预览、执行前检查、节点状态/错误定位/进度/统计 | partial | 实际生成 4 页混排 PDF 及校验清单 · 子工作流、拖线及节点级断点续跑仍待完成 |
| C4-02 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:269](../PRINT_STUDIO_MASTER_PLAN.md) | 建立统一数据流类型：文件集、素材集、图片集、PDF 页集、结构数据、排版文档、输出文件、任务记录 | pending |  |
| C4-03 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:269](../PRINT_STUDIO_MASTER_PLAN.md) | 支持： | pending |  |
| C4-04 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:271](../PRINT_STUDIO_MASTER_PLAN.md) | 输入：文件/文件夹/压缩包/剪贴板/项目/数据表/素材库 | pending |  |
| C4-05 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:272](../PRINT_STUDIO_MASTER_PLAN.md) | 文件：格式转换、筛选、分组、排序、重命名、去重、元数据 | pending |  |
| C4-06 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:273](../PRINT_STUDIO_MASTER_PLAN.md) | 图像：裁切、旋转、尺寸、背景、扫描修整、OCR、水印及色彩 | pending |  |
| C4-07 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:274](../PRINT_STUDIO_MASTER_PLAN.md) | 排版：拼图、N-up、小册子、海报、标签、科研组图、照片书、变量数据及其他适用注册工具 | pending |  |
| C4-08 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:275](../PRINT_STUDIO_MASTER_PLAN.md) | 控制：条件/类型/尺寸分支、分组/记录循环、合并、错误处理 | pending |  |
| C4-09 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:276](../PRINT_STUDIO_MASTER_PLAN.md) | 输出：PDF、图片、SVG、ZIP、校验清单、归档目录、待提交打印任务 | pending |  |
| C4-10 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:278](../PRINT_STUDIO_MASTER_PLAN.md) | 支持工作流版本、导入导出、模板、迁移及明确循环资源上限 | pending |  |
| C4-11 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:278](../PRINT_STUDIO_MASTER_PLAN.md) | 禁止无边界循环和无条件重试 | pending |  |
| C5-01 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:282](../PRINT_STUDIO_MASTER_PLAN.md) | 持久化多任务队列、优先级、可控并行、资源预算、状态持久化、暂停继续、检查点恢复、取消、自动重试及次数/间隔、失败节点/记录重试、执行日志、输出关联、资源用量、历史筛选、统计及崩溃恢复 | pending |  |
| C5-02 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:283](../PRINT_STUDIO_MASTER_PLAN.md) | 无法安全暂停的任务只允许在检查点暂停 | pending |  |
| C5-03 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:283](../PRINT_STUDIO_MASTER_PLAN.md) | 区分取消与完成，清理不完整输出并保留已完成结果 | pending |  |
| C5-04 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:283](../PRINT_STUDIO_MASTER_PLAN.md) | 断点恢复须校验输入、参数及输出状态，防止重复执行或重复打印 | pending |  |
| C5-05 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:284](../PRINT_STUDIO_MASTER_PLAN.md) | 多目录监听、递归及文件类型、文件稳定性、哈希去重、事件合并、输出目录隔离、持久化处理记录、本地定时日/周/月及自定义时间、启停、启动恢复、日志与重试 | pending |  |
| C5-06 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:284](../PRINT_STUDIO_MASTER_PLAN.md) | 默认关闭，用户明确启用 | pending |  |
| C5-07 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:284](../PRINT_STUDIO_MASTER_PLAN.md) | 如无系统后台组件，只声明应用运行期间有效 | pending |  |
| C5-08 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:285](../PRINT_STUDIO_MASTER_PLAN.md) | 默认仅生成待打印任务 | pending |  |
| C5-09 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:285](../PRINT_STUDIO_MASTER_PLAN.md) | 只有用户在实际软件中明确配置自动打印，才可启用并设置设备、份数/范围及重复提交保护 | pending |  |
| C5-10 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:285](../PRINT_STUDIO_MASTER_PLAN.md) | 开发测试不向真实设备自动送纸 | pending |  |
| C6-01 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:289](../PRINT_STUDIO_MASTER_PLAN.md) | 统一命名模板、字段变量、目录结构、同名冲突及序号、按页/分组/记录/分帖/正反面、多格式及并行输出、ZIP、SHA-256 清单、质量/完整性、估算大小（注明估算条件）、导出后打开目录、结果再次导入 | pending |  |
| C6-02 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:289](../PRINT_STUDIO_MASTER_PLAN.md) | 取消/失败保证原始文件安全 | pending |  |
| C6-03 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:289](../PRINT_STUDIO_MASTER_PLAN.md) | 可见进度、重试、临时文件管理 | pending |  |
| C7-01 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:293](../PRINT_STUDIO_MASTER_PLAN.md) | 多项目标签、排序及分离独立窗口、独立撤销/重做、跨项目复制及素材引用、项目关闭提醒、独立设置及后台任务状态 | partial | 跨项目素材引用、撤销和独立恢复通过 · 分离窗口及多项目后台并行仍待完成 |
| C7-02 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:293](../PRINT_STUDIO_MASTER_PLAN.md) | 手动/自动快照、备注/预览、历史差异、恢复、项目迁移、包内哈希、原子保存、自动恢复、相对/绝对路径、素材重定位及嵌入去重 | pending |  |
| C7-03 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:293](../PRINT_STUDIO_MASTER_PLAN.md) | 配置、模板、快捷键、校准档案备份恢复 | pending |  |
| C7-04 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:293](../PRINT_STUDIO_MASTER_PLAN.md) | 背景结果必须携带项目 ID 及版本，不能写入其他项目 | pending |  |
| C8-01 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:297](../PRINT_STUDIO_MASTER_PLAN.md) | 统一插件清单、ID/版本/API 兼容、工具/参数 Schema/布局/图像/格式/导出/模板/节点/打印扫描适配器注册 | pending |  |
| C8-02 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:297](../PRINT_STUDIO_MASTER_PLAN.md) | 管理器安装/卸载/启停、依赖检查、独立设置、日志及故障隔离、安全模式 | pending |  |
| C8-03 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:297](../PRINT_STUDIO_MASTER_PLAN.md) | 第三方代码默认不启用，插件信任及能力明确，适当使用子进程及受限接口 | pending |  |
| C8-04 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:297](../PRINT_STUDIO_MASTER_PLAN.md) | 普通进程隔离不等同于安全沙盒 | pending |  |
| C8-05 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:297](../PRINT_STUDIO_MASTER_PLAN.md) | 提供实际可运行的示例插件及扩展指南 | pending |  |
| C9-01 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:301](../PRINT_STUDIO_MASTER_PLAN.md) | 共享 GUI 核心实现，支持转换、PDF、拼图、N-up、小册子、海报、标签、科研、变量数据、模板、工作流、批量导出、项目检查及校验、明确授权的可选打印 | pending |  |
| C9-02 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:301](../PRINT_STUDIO_MASTER_PLAN.md) | 配置文件、结构化 JSON 结果、日志、准确退出码 | pending |  |
| C9-03 | 0.5.0 | [PRINT_STUDIO_MASTER_PLAN.md:301](../PRINT_STUDIO_MASTER_PLAN.md) | 不得维护两套排版算法 | pending |  |
| D1-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:313](../PRINT_STUDIO_MASTER_PLAN.md) | 检查毫米/磅/像素转换、页面尺寸及方向、页面盒、文档及打印区域、驱动不可打印边距、实际 DPI、裁切、出血、双面翻转和校准矩阵 | pending |  |
| D1-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:313](../PRINT_STUDIO_MASTER_PLAN.md) | 正确支持 100% 实际尺寸、适应纸张、自定义缩放、无边距、混合尺寸/方向/介质 | pending |  |
| D1-03 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:313](../PRINT_STUDIO_MASTER_PLAN.md) | 避免驱动及软件重复 N-up、重复旋转/缩放/双面拼版或重复校准 | pending |  |
| D1-04 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:313](../PRINT_STUDIO_MASTER_PLAN.md) | 严格区分物理纸张和 CropBox | pending |  |
| D2-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:317](../PRINT_STUDIO_MASTER_PLAN.md) | A/B/C、照片纸、Letter/Legal 等北美规格、信封及特殊规格、任意自定义纸张、收藏、介质绑定、页面属性继承/批量、背景图和渐变、镜像装订边距、奇偶页独立边距 | pending |  |
| D2-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:318](../PRINT_STUDIO_MASTER_PLAN.md) | MediaBox/CropBox/TrimBox/BleedBox/ArtBox、每页独立安全区和出血、可配置裁切线、折线、套准标记、色条、灰阶条、页面信息、装订及孔位标记，样式/颜色/偏移/线宽/长度可调，出血延展辅助 | partial | 检查实际 CMYK PDF 绘制操作、TrimBox、标记间距及像素 · 孔位和出血扩展待完成 |
| D2-03 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:319](../PRINT_STUDIO_MASTER_PLAN.md) | 区分只显示的辅助线、真实打印标记及专业 PDF 输出标记 | pending |  |
| D3-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:323](../PRINT_STUDIO_MASTER_PLAN.md) | 输入/输出配置文件及手动覆盖、显示器配置文件、打印机+纸张 ICC、RGB/灰度/适用 CMYK、渲染意图、黑点补偿、配置文件嵌入、转换、软打样、纸白/黑墨模拟、色域警告、对照预览、色彩预设、PDF 输出意图 | partial | 验证嵌入的目标 ICC 字节和原始文字 · 显示器配置与纸白模拟待扩展 |
| D3-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:323](../PRINT_STUDIO_MASTER_PLAN.md) | 尽可能可靠保留专色/叠印/透明度，不做重复转换 | pending |  |
| D3-03 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:325](../PRINT_STUDIO_MASTER_PLAN.md) | 明确区分软件预测和真实打印色彩 | pending |  |
| D3-04 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:325](../PRINT_STUDIO_MASTER_PLAN.md) | 未经纸张/墨水/设备实测不保证色彩一致 | pending |  |
| D3-05 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:325](../PRINT_STUDIO_MASTER_PLAN.md) | CMYK 色块须从实际 CMYK 输出链路验证，不把 RGB 模拟称为原生 CMYK | pending |  |
| D4-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:329](../PRINT_STUDIO_MASTER_PLAN.md) | 文字、矢量、字体子集和 Unicode 映射、嵌入许可及缺失字形、透明度、图像压缩、色彩空间、输出意图、正确页面盒、适用加密、结构完整性 | pending |  |
| D4-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:329](../PRINT_STUDIO_MASTER_PLAN.md) | 支持矢量优先及必要局部栅格回退 | pending |  |
| D4-03 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:330](../PRINT_STUDIO_MASTER_PLAN.md) | 依据可用库及独立验证工具选择实际可支持的 PDF/X-1a、PDF/X-3、PDF/X-4 子集 | pending |  |
| D4-04 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:330](../PRINT_STUDIO_MASTER_PLAN.md) | PDF/A 归档可选 | pending |  |
| D4-05 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:330](../PRINT_STUDIO_MASTER_PLAN.md) | 必须验证适用标准的所有必要条件，不用普通 PDF 添加标识冒充合规 | pending |  |
| D4-06 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:330](../PRINT_STUDIO_MASTER_PLAN.md) | PDF/X/PDF/A 与加密等互斥条件正确禁用 | pending |  |
| D4-07 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:331](../PRINT_STUDIO_MASTER_PLAN.md) | 缺少验证工具时仍可提供普通印刷 PDF，并明确专业标准未验证或不支持，不把自检当独立合规验证 | pending |  |
| D5-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:335](../PRINT_STUDIO_MASTER_PLAN.md) | 规则及预设：图片有效 DPI、过度缩放、缺失字体/嵌入/字形、文本溢出、越界、安全区、出血、意外重叠、隐藏元素、空白页、素材损坏或缺失、透明度、ICC/色彩空间、页面盒、尺寸及介质冲突、驱动能力、小册子页序、双面对位、条码尺寸辅助、文件完整性 | pending |  |
| D5-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:335](../PRINT_STUDIO_MASTER_PLAN.md) | 报告严重级、页/元素定位、过滤、忽略策略、可预览且需确认的自动修复，避免未经授权修改重要文档 | pending |  |
| D6-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:339](../PRINT_STUDIO_MASTER_PLAN.md) | 保留 QPrinter 通用链路，并完善真实平台接口：Windows 系统打印（驱动/系统队列等适用 API），macOS 系统打印及 AirPrint/IPP，Linux CUPS/IPP | pending |  |
| D6-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:339](../PRINT_STUDIO_MASTER_PLAN.md) | 真实查询打印机、状态、纸张/纸盒/介质、质量、分辨率、单双面、色彩、系统属性、无边距、自定义纸型及队列能力 | pending |  |
| D6-03 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:339](../PRINT_STUDIO_MASTER_PLAN.md) | 不支持的控件禁用或有真实替代方式 | pending |  |
| D6-04 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:341](../PRINT_STUDIO_MASTER_PLAN.md) | 设备收藏分组、能力缓存刷新、设备预设、历史细筛、任务详情及重印、指定纸张/面/奇偶页、逐份/逆序、取消、可支持的暂停/恢复 | pending |  |
| D6-05 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:341](../PRINT_STUDIO_MASTER_PLAN.md) | 混合尺寸及介质按连续页自动分单、换纸确认、恢复剩余页、重复提交保护 | pending |  |
| D6-06 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:341](../PRINT_STUDIO_MASTER_PLAN.md) | 严格区分任务提交、设备接受、队列处理及真实出纸，不把系统提交当作完成 | pending |  |
| D7-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:345](../PRINT_STUDIO_MASTER_PLAN.md) | 图示实际纸张、进出纸方向、打印面朝向、长/短边、出纸顺序、对应纸张及页码、反面反序/旋转、可单页打样测定规则、正面完成确认、反面预览、分步重新放纸、双面卡片/标签/小册子对位、透光及镜像预览 | pending |  |
| D7-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:345](../PRINT_STUDIO_MASTER_PLAN.md) | 按设备、纸盒、纸型和方向保存验证规则 | pending |  |
| D7-03 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:345](../PRINT_STUDIO_MASTER_PLAN.md) | 反面提交必须符合用户确认及安全策略 | pending |  |
| D8-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:349](../PRINT_STUDIO_MASTER_PLAN.md) | 分轴比例和偏移、正反独立偏移/旋转、切变、三点及多点仿射拟合、残差及异常值提示、不可打印边距、无边距扩张、实纸尺寸、重复定位精度、屏幕物理尺寸、校准前后对比、报告、历史、导入导出及恢复 | partial | 多点残差和按纸张条件应用仿射测试通过 · 实体进纸及更多驱动配置待验收 |
| D8-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:349](../PRINT_STUDIO_MASTER_PLAN.md) | 按设备唯一标识、规格、介质、纸盒、进纸方向、质量、单/双面隔离档案，防止复用错误配置及重复补偿 | pending |  |
| D9-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:353](../PRINT_STUDIO_MASTER_PLAN.md) | 矢量 RGB/适用原生 CMYK 色块、灰阶、渐变、小字、线宽、横纵细线、棋盘格、通用断线条纹及通道辅助、均匀色块、套色/双面对齐、尺寸、无边距、质量档及重复定位测试 | pending |  |
| D9-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:353](../PRINT_STUDIO_MASTER_PLAN.md) | 参数可调 | pending |  |
| D9-03 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:353](../PRINT_STUDIO_MASTER_PLAN.md) | 保存设备、墨水/碳粉备注、介质、质量、日期、设置、实物图片及对比历史 | pending |  |
| D9-04 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:353](../PRINT_STUDIO_MASTER_PLAN.md) | 通用图案不冒充厂商喷嘴检查，未经验证不发送清洗/维护设备命令 | pending |  |
| D10-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:357](../PRINT_STUDIO_MASTER_PLAN.md) | Linux SANE、Windows WIA 和适用 TWAIN、macOS 可用原生接口、eSCL/AirScan 网络扫描 | pending |  |
| D10-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:357](../PRINT_STUDIO_MASTER_PLAN.md) | 真实发现及能力检测、分辨率、色彩、扫描区域及尺寸、平板/ADF、单双面、多页、预览、进纸异常、状态、取消及结果导入 | pending |  |
| D10-03 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:357](../PRINT_STUDIO_MASTER_PLAN.md) | 网络发现由用户主动启动，限制范围 | pending |  |
| D10-04 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:357](../PRINT_STUDIO_MASTER_PLAN.md) | 可用能力按设备启用，缺少平台能力时可导入系统扫描文件 | pending |  |
| D10-05 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:357](../PRINT_STUDIO_MASTER_PLAN.md) | 模拟设备测试不得标记为实机通过 | pending |  |
| D11-01 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:361](../PRINT_STUDIO_MASTER_PLAN.md) | 生成可保存的真实实测记录：设备及驱动/系统/纸张/质量/设置 | partial | 本地记录写入及读回通过 · 需要真实硬件填写与核查 |
| D11-02 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:361](../PRINT_STUDIO_MASTER_PLAN.md) | A4 与照片纸实际尺寸、边距、100% 1:1、黑白及彩色、网络、手动/自动双面、正反偏移、校准前后、混合纸张、打印与 PDF 对照、平板/多页扫描及 OCR | pending |  |
| D11-03 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:361](../PRINT_STUDIO_MASTER_PLAN.md) | 提供明确测量步骤和结果录入，缺少设备时显示待验证 | pending |  |
| D11-04 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:363](../PRINT_STUDIO_MASTER_PLAN.md) | 对用户常用的佳能 MG3680 彩色喷墨、三星 M2070 黑白激光可提供示例验收流程，但不得假定其特定驱动能力或将其标记为已支持实测 | pending |  |
| D11-05 | 0.6.0 | [PRINT_STUDIO_MASTER_PLAN.md:363](../PRINT_STUDIO_MASTER_PLAN.md) | 实体任务只能由用户在本地执行并记录 | pending |  |
| E1-01 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:375](../PRINT_STUDIO_MASTER_PLAN.md) | 运行真实 GUI，检查菜单、导航、工作台、画布、参数、素材、图层、模板、工作流、任务、打印校准、扫描、图像处理、对话框、设置 | pending |  |
| E1-02 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:375](../PRINT_STUDIO_MASTER_PLAN.md) | 记录修改前后代表性截图 | pending |  |
| E1-03 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:375](../PRINT_STUDIO_MASTER_PLAN.md) | 核查文字截断、布局溢出、参数堆叠、默认控件、入口难找、深浅色/中英不一致、弹窗过多和焦点问题 | pending |  |
| E1-04 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:377](../PRINT_STUDIO_MASTER_PLAN.md) | 在原有三栏和视觉语言上优化 Apple 式精致质感：统一字体层级、间距、圆角、控件高度、图标尺寸线宽、边框、阴影、强调色、语义状态、分隔线、主次按钮、输入框/下拉/滑块/表格/滚动条/菜单/提示、空态/错误/加载/进度、真实响应反馈 | pending |  |
| E1-05 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:377](../PRINT_STUDIO_MASTER_PLAN.md) | 设计 tokens、主题跟随、可选强调色、高对比度、平台原生窗口和辅助技术兼容 | pending |  |
| E1-06 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:377](../PRINT_STUDIO_MASTER_PLAN.md) | 避免滥用模糊、透明、大圆角、低对比度和过度动画 | pending |  |
| E2-01 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:381](../PRINT_STUDIO_MASTER_PLAN.md) | 最近项目/工具/工作流/打印配置、收藏、常用纸张、快速创建、模板、后台任务状态，导航分组折叠和全局搜索/命令面板 | pending |  |
| E2-02 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:381](../PRINT_STUDIO_MASTER_PLAN.md) | 多项目标签及分离窗口、独立预览、多显示器、可停靠面板、自定义工具栏、工作区布局预设、大小/位置/面板状态恢复、全屏/专注模式 | pending |  |
| E2-03 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:381](../PRINT_STUDIO_MASTER_PLAN.md) | 避免跨项目后台状态污染，小屏及高 DPI 适配 | pending |  |
| E3-01 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:385](../PRINT_STUDIO_MASTER_PLAN.md) | 基础/高级参数、分组折叠搜索收藏、单位自动识别及安全表达式、滚轮及键盘微调、每类参数步长、宽高锁定、边距联动、多选混合状态、属性复制批量应用、默认值、历史预设、依赖关系和即时非阻塞校验 | pending |  |
| E3-02 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:385](../PRINT_STUDIO_MASTER_PLAN.md) | 输入中的临时非法文本不强制重置 | pending |  |
| E3-03 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:387](../PRINT_STUDIO_MASTER_PLAN.md) | 可搜索快捷键帮助、自定义、冲突检测、Ctrl/Command 平台习惯、上下文、键盘导航、焦点、撤销历史、非阻塞通知、取消进度、首次使用指引 | pending |  |
| E3-04 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:387](../PRINT_STUDIO_MASTER_PLAN.md) | 界面支持系统减少动态效果 | pending |  |
| E3-05 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:387](../PRINT_STUDIO_MASTER_PLAN.md) | 动画短且可关，不掩盖卡顿 | pending |  |
| E4-01 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:391](../PRINT_STUDIO_MASTER_PLAN.md) | 平滑缩放平移、缩放中心、鼠标/触控板、适应页面/宽度/参考实际尺寸（支持屏幕校准）、选中边框和变换控制、框选、智能辅助线、实时尺寸间距、拖拽提示、右键菜单、图层反馈 | pending |  |
| E4-02 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:391](../PRINT_STUDIO_MASTER_PLAN.md) | 连续页面滚动、虚拟分页总览、双页、书籍阅读顺序和翻页、折叠演示、双面透光、海报总览、灰度及 ICC 软打样、裁切成品、校准前后、原始与排版对照、局部高清检查 | pending |  |
| E5-01 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:395](../PRINT_STUDIO_MASTER_PLAN.md) | 同环境建立可重复 benchmark：冷/热启动、100/500/1000 页 PDF、500/1000/5000 素材、大图、照片书、标签、100/500/1000 元素画布、多项目/后台任务、1200 DPI、大幅面、变量数据、OCR 和节点工作流 | partial | 24/100/500/1000 元素、310 页 PDF 和高分辨率 PNG 实测 · 长期运行及 5000 素材完整交互仍待验收 |
| E5-02 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:395](../PRINT_STUDIO_MASTER_PLAN.md) | 记录系统/硬件/依赖/测试素材/耗时/峰值 RSS | pending |  |
| E5-03 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:395](../PRINT_STUDIO_MASTER_PLAN.md) | 与 v0.2.0 可复现基线及优化前结果比较，不改变输出质量和测试规模制造提升，不承诺未经验证帧率 | pending |  |
| E5-04 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:397](../PRINT_STUDIO_MASTER_PLAN.md) | 优化异步模型、虚拟滚动、视口优先、局部刷新、分级内存/磁盘缓存及淘汰、解码复用、PDF 按页、合并预览事件、取消过期任务、任务优先级、跨项目预算、线程状态隔离、必要外部转换进程隔离、临时资源释放 | pending |  |
| E5-05 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:397](../PRINT_STUDIO_MASTER_PLAN.md) | 避免全局重复样式及对象重建 | pending |  |
| E6-01 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:401](../PRINT_STUDIO_MASTER_PLAN.md) | 横向及纵向分块、PNG/TIFF、多页 TIFF 流式及压缩、目标 ICC 大图、矢量优先、多格式并行、缓存与分块接缝、透明及抗锯齿、取消/清理/恢复、内存和磁盘预算 | partial | 1200 DPI TIFF、透明及多帧按带输出验证通过 · 经典 TIFF 受 4 GiB 文件大小限制 |
| E6-02 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:401](../PRINT_STUDIO_MASTER_PLAN.md) | 超出编码格式或资源限制时给出真实限制及替代策略，不盲目删除上限 | pending |  |
| E6-03 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:401](../PRINT_STUDIO_MASTER_PLAN.md) | PDF/SVG/图片导出的尺寸及栅格质量验证 | pending |  |
| E6-04 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:403](../PRINT_STUDIO_MASTER_PLAN.md) | Windows、macOS Intel/Apple Silicon、Linux 原生环境按可用性测试，Python 3.12/3.13 和 Qt/PySide6、可选依赖、不同系统字体、Unicode/空格/云盘目录、高 DPI、主题 | pending |  |
| E6-05 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:403](../PRINT_STUDIO_MASTER_PLAN.md) | 完善依赖锁和可选 extras，缺少可选组件仍正常启动 | pending |  |
| E6-06 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:403](../PRINT_STUDIO_MASTER_PLAN.md) | 不可用的平台明确待验证 | pending |  |
| E7-01 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:407](../PRINT_STUDIO_MASTER_PLAN.md) | 读取完整历史矩阵，优先补齐尚未接通 GUI/输出/模板/工作流/撤销的功能、无效参数、中英翻译、旧项目迁移及文档，继续消除纯软件 `pending` / `partial` | pending |  |
| E7-02 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:407](../PRINT_STUDIO_MASTER_PLAN.md) | 已有真实功能不重复实现 | pending |  |
| E7-03 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:407](../PRINT_STUDIO_MASTER_PLAN.md) | 依赖设备的验收仍独立保留 | pending |  |
| E7-04 | 0.8.0 | [PRINT_STUDIO_MASTER_PLAN.md:407](../PRINT_STUDIO_MASTER_PLAN.md) | 用户未授权的网络安装或硬件操作不能用来强行完成任务 | pending |  |
| F1-01 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:419](../PRINT_STUDIO_MASTER_PLAN.md) | 遍历需求矩阵、原始需求、全部完成清单、代码、测试、用户文档、历史报告 | pending |  |
| F1-02 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:419](../PRINT_STUDIO_MASTER_PLAN.md) | 每项核对 GUI 入口、真实参数、实现位置、输出、测试证据、平台/依赖、实体设备和发布阻塞状态 | pending |  |
| F1-03 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:419](../PRINT_STUDIO_MASTER_PLAN.md) | 逐个巡检可见菜单、工具栏、右键、设置和所有工具，修复空入口、无作用参数、默认错误、状态未刷新、保存丢参数、无法取消、输出不一致、错误恢复、快捷键和 DPI | pending |  |
| F1-04 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:419](../PRINT_STUDIO_MASTER_PLAN.md) | 不能用删除需求或改变统计定义制造完成 | pending |  |
| F2-01 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:423](../PRINT_STUDIO_MASTER_PLAN.md) | 实际使用真实测试文件及项目运行完整链路，保留产物和可复现命令（必要时采用 Qt Offscreen 或 Xvfb，适用时真实窗口测试）： | pending |  |
| F2-02 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:441](../PRINT_STUDIO_MASTER_PLAN.md) | 不以“窗口没有崩溃”替代端到端输出验证 | pending |  |
| F2-03 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:441](../PRINT_STUDIO_MASTER_PLAN.md) | 依赖缺失的分支明确报告，基础流程仍测试 | pending |  |
| F3-01 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:445](../PRINT_STUDIO_MASTER_PLAN.md) | 真实保留的 0.1/0.2/0.3/0.4/0.5/0.6/0.8 样例（若缺失注明，不虚构）验证项目、坐标、图层、字体、素材、模板、设置、校准、工作流及快照 | partial | 在新版运行 286 项历史回归通过 · 缺少独立发布的中间阶段样例 |
| F3-02 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:445](../PRINT_STUDIO_MASTER_PLAN.md) | 旧版迁移不默认覆盖原件 | pending |  |
| F3-03 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:447](../PRINT_STUDIO_MASTER_PLAN.md) | 审计测试中无意义断言、过度模拟、脱离实际行为、跳过/不稳定/预期失败 | pending |  |
| F3-04 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:447](../PRINT_STUDIO_MASTER_PLAN.md) | 补充单元、属性、集成、GUI、端到端、视觉、兼容、性能、压力、恢复和虚拟设备测试 | pending |  |
| F3-05 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:447](../PRINT_STUDIO_MASTER_PLAN.md) | 尽可能在当前代码执行全部兼容历史测试，报告通过/失败/跳过/xfail/外部限制的准确数量及原因 | pending |  |
| F4-01 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:451](../PRINT_STUDIO_MASTER_PLAN.md) | 验证 PDF 物理尺寸及页面盒、PNG 像素、TIFF DPI 元数据、SVG 尺寸及矢量、字体嵌入及可搜索性、透明、遮罩、裁切、渐变、阴影、表格及富文本、分块接缝、ICC、条码/二维码/标定识别、双面变换、页序、重叠、占用区域、比例尺、纸制品尺寸 | pending |  |
| F4-02 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:451](../PRINT_STUDIO_MASTER_PLAN.md) | 能使用独立解析器/识别器时交叉验证 | pending |  |
| F4-03 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:451](../PRINT_STUDIO_MASTER_PLAN.md) | 专业标准声明必须有独立适用验证报告 | pending |  |
| F5-01 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:455](../PRINT_STUDIO_MASTER_PLAN.md) | 反复开关项目、并行多项目、频繁编辑/撤销/预览、大素材、多导出、持续工作流、长任务、强制终止、恢复、缓存及临时文件、RSS、线程/进程/文件句柄泄漏、磁盘不足、权限、占用、源文件移动、外部转换异常 | pending |  |
| F5-02 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:455](../PRINT_STUDIO_MASTER_PLAN.md) | 失败不能误报成功 | pending |  |
| F5-03 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:455](../PRINT_STUDIO_MASTER_PLAN.md) | 修复后增加回归测试 | pending |  |
| F6-01 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:459](../PRINT_STUDIO_MASTER_PLAN.md) | ZIP/CBZ/项目路径穿越、SVG/HTML 危险外链和脚本、PDF/图像异常及资源消耗、表达式及 CLI/外部转换参数、插件信任、临时文件权限、日志脱敏、密码、打印记录、网络发现、默认离线 | pending |  |
| F6-02 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:459](../PRINT_STUDIO_MASTER_PLAN.md) | 不得将格式校验/进程隔离夸大为绝对安全 | pending |  |
| F6-03 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:461](../PRINT_STUDIO_MASTER_PLAN.md) | 审计直接/关键传递依赖、漏洞/版本/兼容性、分发权限、字体、图标、模板、模型及可选系统程序 | pending |  |
| F6-04 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:461](../PRINT_STUDIO_MASTER_PLAN.md) | 重点检查 PDF 引擎（包括当前选用 MuPDF/PyMuPDF 的许可义务）、Qt/PySide6、OCR、图像处理组件与项目许可相容性 | pending |  |
| F6-05 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:461](../PRINT_STUDIO_MASTER_PLAN.md) | 必要时提出有证据的合规方案，不擅自改许可证或用未获授权商业许可代替 | pending |  |
| F6-06 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:461](../PRINT_STUDIO_MASTER_PLAN.md) | 未解决的重大分发风险阻塞相关发行 | pending |  |
| F7-01 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:465](../PRINT_STUDIO_MASTER_PLAN.md) | 在实际可用原生环境/CI 运行 Windows、macOS Intel/ARM、Linux 及源码/冻结/便携/安装版本：首次启动、无开发环境启动、用户数据目录、配置、图标、文件关联、打开项目、导出、打印入口、升级及卸载保留数据 | pending |  |
| F7-02 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:465](../PRINT_STUDIO_MASTER_PLAN.md) | 配置存在不等于构建成功 | pending |  |
| F7-03 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:467](../PRINT_STUDIO_MASTER_PLAN.md) | 整合 D 阶段真实设备验收矩阵，保存实体测量结果 | pending |  |
| F7-04 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:467](../PRINT_STUDIO_MASTER_PLAN.md) | 用户尚未执行的物理测试列待验证，禁止以虚拟证据补充实测状态 | pending |  |
| F7-05 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:467](../PRINT_STUDIO_MASTER_PLAN.md) | 若无法运行平台 CI，提供可重复命令及工作流，保留相应平台待验证 | pending |  |
| F8-01 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:471](../PRINT_STUDIO_MASTER_PLAN.md) | 更新与实际按钮一致的快速入门、工具索引、完整功能说明、教程、快捷键、设置、模板、工作流、CLI、扩展、可选依赖、恢复、故障和硬件验收 | pending |  |
| F8-02 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:471](../PRINT_STUDIO_MASTER_PLAN.md) | 报告需给出剩余未验证项目、外部限制和发布支持范围 | pending |  |
| F8-03 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:473](../PRINT_STUDIO_MASTER_PLAN.md) | 发布阻塞至少包含：启动/安装失败、数据丢失、原件覆盖、严重崩溃、核心打印物理尺寸错误、页序或双面逻辑错误、PDF 重要内容丢失、旧项目无法迁移、保存恢复不可靠、未经确认提交打印、重大安全或分发许可问题、已声明核心功能失效、必需目标平台未验证构建 | pending |  |
| F8-04 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:473](../PRINT_STUDIO_MASTER_PLAN.md) | 不能仅标记已知限制来绕过核心阻塞 | pending |  |
| G1-01 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:485](../PRINT_STUDIO_MASTER_PLAN.md) | 从 F 阶段证据出发，仅补齐必要历史需求、缺陷、兼容、体验、性能及安全问题 | pending |  |
| G1-02 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:485](../PRINT_STUDIO_MASTER_PLAN.md) | 避免无关大规模架构重构或新增功能 | pending |  |
| G1-03 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:485](../PRINT_STUDIO_MASTER_PLAN.md) | 逐项修复发布阻塞，保留回归证据 | pending |  |
| G1-04 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:487](../PRINT_STUDIO_MASTER_PLAN.md) | 完整覆盖最终模块：导入、素材、纸张页面、自由画布、字体富文本、矢量、拼图、N-up、小册子、折页、海报、反向拼接、证件照、标签卡片证书、日历、归档、科研、工程/标定、照片书、纸制品、图像处理、PDF、OCR、装箱、复用、变量、模板、工作流、任务、多项目、项目快照恢复、色彩、印前、导出、打印机、双面、校准、维护辅助、扫描、插件、CLI、设置备份 | pending |  |
| G1-05 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:489](../PRINT_STUDIO_MASTER_PLAN.md) | 全部适用模块检查输入→参数→编辑→预览→保存→输出 | pending |  |
| G1-06 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:489](../PRINT_STUDIO_MASTER_PLAN.md) | 适用时测试打印、模板、工作流和 CLI | pending |  |
| G1-07 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:489](../PRINT_STUDIO_MASTER_PLAN.md) | 外部能力和可选依赖独立声明，历史需求不删除 | pending |  |
| G2-01 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:493](../PRINT_STUDIO_MASTER_PLAN.md) | 名称、图标、标题、关于、版本、许可、主题及双语、首次启动/快速入门、示例、模板、快捷键、错误/空态/加载/进度、设备和依赖状态、日志及用户目录、备份、安全模式 | pending |  |
| G2-02 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:493](../PRINT_STUDIO_MASTER_PLAN.md) | 默认核心功能无需手工安装众多附加开发组件 | pending |  |
| G2-03 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:495](../PRINT_STUDIO_MASTER_PLAN.md) | 可选依赖管理页：Office、HEIF、RAW、OpenCV、OCR、本地背景模型、扫描及专业验证，显示安装状态/版本/影响/说明/重新检测/启停 | pending |  |
| G2-04 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:495](../PRINT_STUDIO_MASTER_PLAN.md) | 不默认下载大型模型或修改系统权限 | pending |  |
| G3-01 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:499](../PRINT_STUDIO_MASTER_PLAN.md) | Windows：目录式冻结包、便携 ZIP、EXE、安装程序、开始菜单、可选桌面快捷方式、图标及文件关联、升级/卸载、独立用户目录 | pending |  |
| G3-02 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:500](../PRINT_STUDIO_MASTER_PLAN.md) | macOS：原生 `.app`、适用 ZIP/DMG、Apple Silicon 和实际支持的 Intel、应用资源及文件关联、原生对话框和权限 | pending |  |
| G3-03 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:500](../PRINT_STUDIO_MASTER_PLAN.md) | 仅持真实凭据及明确授权时签名/公证，无签名如实标注 | partial | 原生 x86-64 冻结包启动及五格式输出验证通过 · 其他 Linux 发行版桌面依赖待验收 |
| G3-04 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:501](../PRINT_STUDIO_MASTER_PLAN.md) | Linux：实际可构建目录包/ZIP 及适合的 AppImage 或其他格式、Desktop Entry、图标、文件关联、CUPS/SANE 可选依赖及用户目录 | pending |  |
| G3-05 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:502](../PRINT_STUDIO_MASTER_PLAN.md) | CI 原生构建矩阵、锁定依赖、版本注入、资源、测试、冻结包冒烟、安装检查、发行命名、SHA-256、SBOM、许可证、构建日志及失败定位、发行说明 | pending |  |
| G3-06 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:504](../PRINT_STUDIO_MASTER_PLAN.md) | 必须实际构建当前环境可构建产物 | pending |  |
| G3-07 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:504](../PRINT_STUDIO_MASTER_PLAN.md) | 原生平台缺失时只交付配置及命令，不伪造成功，不上传公开发行站点，不自动 push 或发布 GitHub Release | pending |  |
| G3-08 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:504](../PRINT_STUDIO_MASTER_PLAN.md) | 用户未授权的外部服务、签名或账号不得擅自使用 | pending |  |
| G4-01 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:508](../PRINT_STUDIO_MASTER_PLAN.md) | 核对项目元数据、应用/关于/安装程序/发行包版本、README、更新日志、文档、配置和构建脚本 | pending |  |
| G4-02 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:508](../PRINT_STUDIO_MASTER_PLAN.md) | 项目容器、模板、工作流、插件 API 的独立格式版本按实际兼容规则管理，不与产品版本盲目绑定 | pending |  |
| G4-03 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:510](../PRINT_STUDIO_MASTER_PLAN.md) | 未通过发布门槛时使用合规候选版本标识（Python 包版本如 `1.0.0rc1`，产品显示可为 `1.0.0-rc.1`），并记录真实状态 | pending |  |
| G4-04 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:510](../PRINT_STUDIO_MASTER_PLAN.md) | 通过后再统一 1.0.0 | pending |  |
| G5-01 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:514](../PRINT_STUDIO_MASTER_PLAN.md) | 中文完整用户手册及主要英文使用说明、快速入门、功能索引、专业排版/照片/N-up/书籍/折页/画布/科研/标签/归档/图像/PDF/工作流/打印校准/扫描/ICC/项目模板等教程、设置、快捷键、备份恢复、可选组件、跨平台限制、故障、硬件验收、CLI/插件/开发维护指南 | pending |  |
| G5-02 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:516](../PRINT_STUDIO_MASTER_PLAN.md) | 内置真实可编辑模板及示例：九宫格、证件照、PDF 合版、小册子/折页、海报、双面卡片、标签证书、日历/打卡、光盘盒、科研、照片书、纸制品、标定、质量/校准测试、变量及工作流 | pending |  |
| G5-03 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:516](../PRINT_STUDIO_MASTER_PLAN.md) | 每个示例能够打开及实际导出 | pending |  |
| G5-04 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:516](../PRINT_STUDIO_MASTER_PLAN.md) | 资源有分发权限，不含不必要的个人数据 | pending |  |
| G6-01 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:520](../PRINT_STUDIO_MASTER_PLAN.md) | 运行基础依赖安装、核心启动、全量回归、端到端 GUI、视觉、性能、迁移、安全、依赖与许可证、构建/发行包启动、可用平台安装/升级/卸载、示例、PDF/SVG/PNG/TIFF 等输出、虚拟打印/扫描及真实可获得的平台硬件证据 | pending |  |
| G6-02 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:522](../PRINT_STUDIO_MASTER_PLAN.md) | 保存准确的测试计数、命令、版本、环境、失败及限制，不以跳过关键测试满足门槛 | pending |  |
| G6-03 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:522](../PRINT_STUDIO_MASTER_PLAN.md) | 任何新缺陷直接修复、补测试、重新运行相关及全量回归 | pending |  |
| G7-01 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:526](../PRINT_STUDIO_MASTER_PLAN.md) | [ ] 已声明的核心软件功能真实可用，全部核心历史需求具有完整验收证据 | pending |  |
| G7-02 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:526](../PRINT_STUDIO_MASTER_PLAN.md) | 纯软件必需需求没有未处理的 `pending`、`partial` 或 `implemented_unverified` | pending |  |
| G7-03 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:527](../PRINT_STUDIO_MASTER_PLAN.md) | [ ] 全量必要测试通过，跳过或预期失败仅限明确非核心/外部条件，且不影响正式支持范围 | pending |  |
| G7-04 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:528](../PRINT_STUDIO_MASTER_PLAN.md) | [ ] 历史真实样例迁移、保存、原子写入、自动恢复、原件保护通过 | pending |  |
| G7-05 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:529](../PRINT_STUDIO_MASTER_PLAN.md) | [ ] 核心排版、物理尺寸、预览和输出、矢量/文字质量、页序、双面规则、科研及标定尺寸通过独立软件验证 | pending |  |
| G7-06 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:530](../PRINT_STUDIO_MASTER_PLAN.md) | [ ] 核心 GUI 真实操作、主题/语言、响应、可用性及主要压力场景通过 | pending |  |
| G7-07 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:531](../PRINT_STUDIO_MASTER_PLAN.md) | [ ] 默认离线及隐私策略、插件信任、文件安全、任务取消、实体打印确认策略通过 | pending |  |
| G7-08 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:532](../PRINT_STUDIO_MASTER_PLAN.md) | [ ] 无未解决的重大安全、许可证、核心功能、数据损坏和输出错误阻塞 | pending |  |
| G7-09 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:533](../PRINT_STUDIO_MASTER_PLAN.md) | [ ] 在每个正式声明支持的必需平台完成原生构建及发行包启动/核心流程验证 | pending |  |
| G7-10 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:533](../PRINT_STUDIO_MASTER_PLAN.md) | 至少实际目标使用平台的核心打印链路完成真实硬件验收 | pending |  |
| G7-11 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:533](../PRINT_STUDIO_MASTER_PLAN.md) | 未验证平台或设备不得宣传为已验证支持 | pending |  |
| G7-12 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:534](../PRINT_STUDIO_MASTER_PLAN.md) | [ ] 专业 PDF/色彩标准只声明实际独立验证的子集 | pending |  |
| G7-13 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:534](../PRINT_STUDIO_MASTER_PLAN.md) | 未验证高级标准作为限制，而非伪造合规 | pending |  |
| G7-14 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:535](../PRINT_STUDIO_MASTER_PLAN.md) | [ ] 发行包、文档、版本号、依赖、许可、校验和、测试及构建证据完整一致 | pending |  |
| G7-15 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:537](../PRINT_STUDIO_MASTER_PLAN.md) | 如果实体打印机/扫描仪或目标原生系统不可用，完整实现并验证当前环境中能完成的部分，明确区分设备选项是否可用，输出候选发行包及本地验收清单 | pending |  |
| G7-16 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:537](../PRINT_STUDIO_MASTER_PLAN.md) | 核心打印链路未通过目标实际环境验收时，保持候选版，不将其强行改名正式版 | pending |  |
| G7-17 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:537](../PRINT_STUDIO_MASTER_PLAN.md) | 用户后续提供实测记录后，验证证据并继续 G 阶段收尾 | pending |  |
| G7-18 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:539](../PRINT_STUDIO_MASTER_PLAN.md) | 非核心可选功能若确实因外部依赖或平台能力无法实现，可明确标注范围及原因，但不可单方面把历史核心要求改为可选 | pending |  |
| G7-19 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:539](../PRINT_STUDIO_MASTER_PLAN.md) | 不要为追求形式上的 100% 将未完成项目删除 | pending |  |
| G8-01 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:543](../PRINT_STUDIO_MASTER_PLAN.md) | 完整源码、可运行 GUI、锁定依赖、可选依赖、跨平台启动和构建脚本 | pending |  |
| G8-02 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:544](../PRINT_STUDIO_MASTER_PLAN.md) | 实际构建及验证的发行产物 | pending |  |
| G8-03 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:544](../PRINT_STUDIO_MASTER_PLAN.md) | 其他平台真实构建配置及待验收说明 | pending |  |
| G8-04 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:545](../PRINT_STUDIO_MASTER_PLAN.md) | 应用图标及资源、模板库、示例项目、示例工作流 | pending |  |
| G8-05 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:546](../PRINT_STUDIO_MASTER_PLAN.md) | 用户手册、快速入门、开发者/CLI/插件/维护及本地硬件指南 | pending |  |
| G8-06 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:547](../PRINT_STUDIO_MASTER_PLAN.md) | 第三方许可证、SBOM、构建日志、发行文件 SHA-256 | pending |  |
| G8-07 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:548](../PRINT_STUDIO_MASTER_PLAN.md) | 自动化、端到端、视觉、性能、安全及许可证、历史兼容验收报告 | pending |  |
| G8-08 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:549](../PRINT_STUDIO_MASTER_PLAN.md) | 平台和硬件矩阵、完整历史需求追踪、功能清单、已知限制、阻塞清单 | pending |  |
| G8-09 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:550](../PRINT_STUDIO_MASTER_PLAN.md) | 完整 CHANGELOG 和正式版（或候选版）发行说明 | pending |  |
| G8-10 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:551](../PRINT_STUDIO_MASTER_PLAN.md) | 可重复构建能力及下一次恢复所需的持久化检查点 | pending |  |
| G8-11 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:553](../PRINT_STUDIO_MASTER_PLAN.md) | 满足门槛后统一 1.0.0，更新实际报告，保留源码/用户数据和证据，清理仅本次产生的无用临时构建文件 | pending |  |
| G8-12 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:553](../PRINT_STUDIO_MASTER_PLAN.md) | 不删除用户已有产物 | pending |  |
| G8-13 | 1.0.0 | [PRINT_STUDIO_MASTER_PLAN.md:553](../PRINT_STUDIO_MASTER_PLAN.md) | 若未满足门槛，列明剩余问题与最小本地验收操作，保留候选状态 | pending |  |
| HIST-0.1-07 | history | [archive/v0.1.0-功能完成清单.md:7](../archive/v0.1.0-功能完成清单.md) | 已实现。PySide6 双语、明暗主题、可调侧栏、可配置快捷键、命令面板、项目封装、原子保存、自动保存与恢复、最近项目和素材重定位。 | pending |  |
| HIST-0.1-08 | history | [archive/v0.1.0-功能完成清单.md:8](../archive/v0.1.0-功能完成清单.md) | 部分实现。图片、多帧 TIFF/GIF/WebP、SVG、PDF、ZIP/CBZ、TXT、HTML 文本、Office 适配。支持拖拽、文件夹、剪贴板、排序、查找、素材页操作。HTML 仅提取文本，Office 和 HEIC 需要本地依赖。分组、虚拟滚动素材库及缓存清理界面待实现。部分拖拽排序场景取决于 Qt 原生列表行为。 | pending |  |
| HIST-0.1-09 | history | [archive/v0.1.0-功能完成清单.md:9](../archive/v0.1.0-功能完成清单.md) | 部分实现。A/B/C、照片纸、北美规格、自定义尺寸、单位、方向、混合尺寸、四边页边距、透明或纯色背景、DPI、安全线和 PDF TrimBox。页面背景图可用底层素材制作。支持批量添加可编辑页眉、页脚和水印。纸型属性绑定和复杂出血策略待完善。 | pending |  |
| HIST-0.1-10 | history | [archive/v0.1.0-功能完成清单.md:10](../archive/v0.1.0-功能完成清单.md) | 部分实现。网格、横纵拼接、主副图、瀑布流、交错、拍立得、连续分页、文件名、基础裁切和缩放。圆形照片裁切、EXIF 分组与布局推荐待实现。 | pending |  |
| HIST-0.1-11 | history | [archive/v0.1.0-功能完成清单.md:11](../archive/v0.1.0-功能完成清单.md) | 部分实现。自定义行列、顺序、自动旋转、裁切填充、边框、空位、页码语法、混合来源。预设经模板中心选择。固定单元格物理尺寸、更多方向组合、最后一页填充策略待实现。 | pending |  |
| HIST-0.1-12 | history | [archive/v0.1.0-功能完成清单.md:12](../archive/v0.1.0-功能完成清单.md) | 部分实现。骑马钉、左/右/顶部装订、分帖、尾部补空、正反成对、双面翻转选择、纸厚爬移、折线、正反分别输出。实际装订方向已作算法测试。独立封皮、胶装、三折页、多折页、装订说明与最终阅读模拟待实现。 | pending |  |
| HIST-0.1-13 | history | [archive/v0.1.0-功能完成清单.md:13](../archive/v0.1.0-功能完成清单.md) | 部分实现。自动/手动分片、尺寸、重叠、编号、多顺序和按范围重打。扫描件逆向拼接采用规则网格。可查看整图分片示意。内容感知跳空白与自动图像配准待实现。 | pending |  |
| HIST-0.1-14 | history | [archive/v0.1.0-功能完成清单.md:14](../archive/v0.1.0-功能完成清单.md) | 部分实现。内置可编辑毫米规格、自动排满、重复、混排、转向优化、裁切和边框。人脸位置辅助、背景移除、面向特定证件地区的自动合规校验待实现。 | pending |  |
| HIST-0.1-15 | history | [archive/v0.1.0-功能完成清单.md:15](../archive/v0.1.0-功能完成清单.md) | 部分实现。尺寸可调标签、流水号、卡片基础排版、二维码、Code 128、光盘与盒封面、方格/点阵/横线/棋盘格、校准页。日历、证书族、双面卡片对位向导、AprilTag/ArUco、纸模型等专用生成器待实现。 | pending |  |
| HIST-0.1-16 | history | [archive/v0.1.0-功能完成清单.md:16](../archive/v0.1.0-功能完成清单.md) | 部分实现。编辑物理坐标、鼠标移缩转、框选、层级、锁定/隐藏、分组、复制、对齐/分布、网格吸附、撤销/重做、基础字体、文本动态页码。富文本、系统字体选择、可编辑表格、自定义参考线及智能元素吸附待实现。预览在鼠标操作完成后更新像素。 | pending |  |
| HIST-0.1-17 | history | [archive/v0.1.0-功能完成清单.md:17](../archive/v0.1.0-功能完成清单.md) | 部分实现。混合尺寸、旋转、顺序与面积策略、避开占用矩形、标签和照片按首张纸行数复用。生成后显示可用区域占用率。多方案交互比较待实现。 | pending |  |
| HIST-0.1-18 | history | [archive/v0.1.0-功能完成清单.md:18](../archive/v0.1.0-功能完成清单.md) | 部分实现。CSV/XLSX/JSON 字段、文本/图片/二维码/Code 128、前后缀与补零、每条份数、缺字段报错、合并多页输出。逐记录独立命名输出和记录映射管理待实现。 | pending |  |
| HIST-0.1-19 | history | [archive/v0.1.0-功能完成清单.md:19](../archive/v0.1.0-功能完成清单.md) | 部分实现。非破坏性色彩增强、二值化、锐化、降噪、反色、灰度、内容级淡墨、裁白边和手动裁切。透视校正、扫描去斜、阴影清理、色温与独立通道待实现。 | pending |  |
| HIST-0.1-20 | history | [archive/v0.1.0-功能完成清单.md:20](../archive/v0.1.0-功能完成清单.md) | 部分实现。直接结构合并、拆分、顺序、复制、空白、旋转、交错扫描、无损压缩、OCR 与密码。画布支持裁切、页尺寸、背景、页码、矢量合成及栅格效果。结构重排导出的高级交互功能和加密写出待完善。 | pending |  |
| HIST-0.1-21 | history | [archive/v0.1.0-功能完成清单.md:21](../archive/v0.1.0-功能完成清单.md) | 部分实现。长/短边、正反独立输出、透光叠加、反序、分轴比例与偏移、反面补偿、按打印机名称加载方案。进出纸交互示意、多纸种校准档案及切变矩阵待实现。 | pending |  |
| HIST-0.1-22 | history | [archive/v0.1.0-功能完成清单.md:22](../archive/v0.1.0-功能完成清单.md) | 需要本地硬件验证。由 QPrinter 与系统属性提交，支持设备能力读取、驱动纸盒及纸型、打印历史和重印。可用 CUPS 命令时管理队列。驱动支持度、非等距边距、打印方向、纸张、对位与真实尺寸需实机确认。 | pending |  |
| HIST-0.1-23 | history | [archive/v0.1.0-功能完成清单.md:23](../archive/v0.1.0-功能完成清单.md) | 部分实现。发现空白页、尺寸混合、超出纸张/安全边距、素材丢失、图片有效 DPI 偏低。导入图片的 ICC 转 RGB，兼容格式可转换并嵌入目标 ICC。软打样、专色、PDF/X、输出意图和字体嵌入综合报告待实现。 | pending |  |
| HIST-0.1-24 | history | [archive/v0.1.0-功能完成清单.md:24](../archive/v0.1.0-功能完成清单.md) | 部分实现。当前页、缩略图、双页展开、双面叠加、灰度、全屏、参考实物大小、标尺和校准预览。部分缩略图延迟生成。海报具备拼接总览。分页全览和装订折叠动画待实现。 | pending |  |
| HIST-0.1-25 | history | [archive/v0.1.0-功能完成清单.md:25](../archive/v0.1.0-功能完成清单.md) | 部分实现。多页 PDF、PNG/JPEG/TIFF/WEBP/BMP、页码范围、正反导出、DPI、质量、透明、目录创建。PDF 保留内容矢量的前提是操作本身可用矢量表达。SVG 仅导入，PDF/X、输出命名模板、成组 ZIP 待实现。 | pending |  |
| HIST-0.1-26 | history | [archive/v0.1.0-功能完成清单.md:26](../archive/v0.1.0-功能完成清单.md) | 部分实现。12 个含真实预览的内置模板，搜索和收藏，可保存、删除自定义工具参数。自定义项目可作为排版样板。自由编辑模板目录、共享预设 import/export 与自定义预设缩略图待实现。 | pending |  |
| HIST-0.1-27 | history | [archive/v0.1.0-功能完成清单.md:27](../archive/v0.1.0-功能完成清单.md) | 部分实现。可排序工作流步骤、JSON 参数、本地预设、可取消后台运行和 CLI。持久化多任务队列、暂停恢复、失败自动重试、目录监听及批量输出命名待实现。 | pending |  |
| HIST-0.1-28 | history | [archive/v0.1.0-功能完成清单.md:28](../archive/v0.1.0-功能完成清单.md) | 部分实现。毫米坐标、工具注册、无 Qt 布局函数、后台串行任务、按页加载 PDF、GPU 无依赖、动态预览分辨率、流式多页 TIFF。运行时第三方插件加载、智能磁盘缓存配额与进程隔离待实现。 | pending |  |
| HIST-0.1-29 | history | [archive/v0.1.0-功能完成清单.md:29](../archive/v0.1.0-功能完成清单.md) | 已实现。启动脚本、代码和依赖、示例项目及图片/PDF、内置模板、许可证、使用与扩展文档、Qt 无头和虚拟打印测试。Windows、macOS 与真实硬件交互需本地验收。 | pending |  |
| HIST-0.2-07 | history | [功能完成清单.md:7](../功能完成清单.md) | 已实现并通过测试。「纸张 / 元素」输入框，画布方向键。geometry、canvas。测试混合单位、撤销和尺寸。。暂无每种参数单独的自定义键盘步长。 | pending |  |
| HIST-0.2-08 | history | [功能完成清单.md:8](../功能完成清单.md) | 部分实现。「纸张 → 智能边缘与中心吸附」。canvas、render。边缘与中心、辅助线和 Alt 暂停吸附已接通。现有拖拽测试仍通过。。小型页面至多 24 个可见元素有独立预览代理。大型页面沿用轮廓反馈。多选等距吸附、脏区域精细重算、旋转中心编辑和标尺拖出参考线尚未实现。 | pending |  |
| HIST-0.2-09 | history | [功能完成清单.md:9](../功能完成清单.md) | 部分实现。「添加元素 → 富文本 / 表格 → 编辑内容」。workspace_views、type_layout、render。测试可搜索文字、粗体、中文、合并列和矢量输出。。字体选择器显示系统字体，实际 PDF 富文本字体依赖 MuPDF 可用字形和回退。可选区加粗、斜体、下划线、字号、对齐。文字沿路径、竖排、复杂段落、溢出报告、连续文本框、贝塞尔路径编辑尚未实现。 | pending |  |
| HIST-0.2-10 | history | [功能完成清单.md:10](../功能完成清单.md) | 已实现并通过测试。「元素 → 形状遮罩」。local_documents、render。椭圆、爱心、六角、星形、三角及单个 SVG polygon。验证 PDF 裁切、SVG 路径和透明输出。。SVG 遮罩接受一个无变换多边形。任意 Bézier、多个子轮廓、图层混合、元素阴影和渐变文字尚未实现。 | pending |  |
| HIST-0.2-11 | history | [功能完成清单.md:11](../功能完成清单.md) | 部分实现。「纸张 → 印刷区域与纸张」。workspace_views、model、render。背景图、纵向渐变、纸型、参考线、镜像边距、页面盒范围和批量应用。测试 MediaBox、CropBox、TrimBox、BleedBox、ArtBox。。自定义纸张收藏、页面属性继承、全套套准标记和个性化折线样式尚未实现。 | pending |  |
| HIST-0.2-12 | history | [功能完成清单.md:12](../功能完成清单.md) | 部分实现。「视图 → 页面管理」。workspace_views、workspace_state、canvas。批量选页、移首尾、复制、删除、套用纸张。缩略图通过列表模型按需计算。测试跳页、双页和深色切换。。连续阅览、阅读顺序重建、翻页动画、屏幕物理尺寸校准和交互折叠演示尚未实现。 | pending |  |
| HIST-0.2-13 | history | [功能完成清单.md:13](../功能完成清单.md) | 已实现并通过测试。「文件 → 导入」。sources、local_documents。HTML、Markdown 保留标题、段落、表格、基础 CSS、安全相对路径图片。测试 PDF 文字和图片。。HTML 适配静态内容。复杂 CSS、JavaScript、外链 CSS 与外部图片未纳入离线布局。SVG 拒绝危险外部引用。 | pending |  |
| HIST-0.2-14 | history | [功能完成清单.md:14](../功能完成清单.md) | 受平台或可选依赖限制。「本机导入能力」。sources。Office 支持 LibreOffice 或 Windows COM，RAW 需 rawpy，HEIF 需 pillow-heif。AVIF/ICO/APNG 和 EPUB 有适配入口。。Office 应用安装与 COM 实机保真、不同 RAW 机型和复杂 EPUB 待扩展验证。 | pending |  |
| HIST-0.2-15 | history | [功能完成清单.md:15](../功能完成清单.md) | 部分实现。素材右键编辑分组、标签、收藏、内容哈希及定位文件夹。筛选支持扩展名、标签、分组、像素、大小、拍摄时间与收藏。设置可清理再生缩略图。。大素材库的分组树、网格和详细视图切换、素材独立虚拟列表、批量重定位和跨项目素材库尚未实现。 | pending |  |
| HIST-0.2-16 | history | [功能完成清单.md:16](../功能完成清单.md) | 部分实现。「拼图与联系表」。tools、advanced_layout、render。增加等高自适应行、日期及目录分组标题、五种形状可编辑拼图。。支持手动移动单件。方案推荐比较、拖拽交换网格、跨格、自动复杂马赛克、数字文字形状和主体裁切策略仍待实现。 | pending |  |
| HIST-0.2-17 | history | [功能完成清单.md:17](../功能完成清单.md) | 已实现并通过测试。「多页合版 → 高级参数」。advanced_layout。固定格宽高、自动容量、固定成品、行列尺寸序列、新方向、自定义格序、禁用格、起始格、末页重复或居中和裁切标记。。禁用格作用于各页。已有保留格或起始偏移时保持原格位。合并跨格、拖动格线、正反面不同规则待实现。 | pending |  |
| HIST-0.2-18 | history | [功能完成清单.md:18](../功能完成清单.md) | 部分实现。「小册子」「宣传折页」「胶装与活页」「书籍封面」。layout、advanced_layout。骑马钉分帖和补空延续。新增对折、卷折、Z 折、四面板手风琴、镜像装订边、活页孔位与书衣。测试翻转、卷折缩边、封面物理宽度。。折页预设需打样核对实物。锁线完整流程、十字折、自定义折叠图、章节起始和阅读顺序模拟尚未实现。 | pending |  |
| HIST-0.2-19 | history | [功能完成清单.md:19](../功能完成清单.md) | 部分实现。「海报分割」与「扫描件拼接」。layout、tools。横竖独立重叠、按墨迹比例跳空白、分片总览和页码导出。。反向可按规则网格拼接。手动控制点、图像配准、融合、非规则自动找接缝与拖动分割线尚未实现。 | pending |  |
| HIST-0.2-20 | history | [功能完成清单.md:20](../功能完成清单.md) | 部分实现。「证件照 → 高级参数」。tools、imageops。保持毫米尺寸。可用电子版逐张输出，显示不打印的头部参考线。OpenCV 可尝试单人脸构图。。未识别可靠单人脸时可手工裁切。背景分割和替换、肩部识别、清晰度和机构审核均未完成。 | pending |  |
| HIST-0.2-21 | history | [功能完成清单.md:21](../功能完成清单.md) | 部分实现。「标签与卡片」「证书与纪念页」「日历与周计划」。tools、generators。证书字段复用变量数据。月历含事件和周数，周计划按周生成。。其他条码和双面卡片通用模板、事件文件整批导入、年历/日历日照和习惯追踪等尚未完成。 | pending |  |
| HIST-0.2-22 | history | [功能完成清单.md:22](../功能完成清单.md) | 部分实现。「学习与坐标纸」「视觉标定板」「特种纸与校准」。generators、tools。增加米字/田字、英语格、五线谱、标尺和对数坐标。测试圆点实际间距和 AprilTag 实际 ID。。ArUco、ChArUco、AprilTag 需 OpenCV。目录归档、光盘弧形文字、多碟专版和文件校验清单生成器尚未实现。 | pending |  |
| HIST-0.2-23 | history | [功能完成清单.md:23](../功能完成清单.md) | 已实现并通过测试。「科研组图」。advanced_layout。定宽、自动子图编号、保比例、图例、标定比例尺、局部放大和连接。测试比例尺的像素到毫米换算、矢量输出和实尺寸。。局部框使用归一化坐标。原始结果不修改。高级不规则拼板、独立批量匹配对照结构和自动传统图例待实现。 | pending |  |
| HIST-0.2-24 | history | [功能完成清单.md:24](../功能完成清单.md) | 部分实现。「照片书」。advanced_layout。封面、目录、按月或文件夹分章和章节隔页。共用整页或双页预览。。跨页大图、照片书阅读播放、跨页装订分析和一键转换整书骑马钉尚未实现。 | pending |  |
| HIST-0.2-25 | history | [功能完成清单.md:25](../功能完成清单.md) | 部分实现。「纸制品展开图」。generators。长方盒、信封、纸套、折卡、圆筒辅助线，支持毫米、搭边与纸厚。测试矢量及折线尺寸。。抽屉、天地盖、多面体、立体装饰和三维预览尚未实现。纸厚模型需用实际材质打样。 | pending |  |
| HIST-0.2-26 | history | [功能完成清单.md:26](../功能完成清单.md) | 需要真实硬件验证。「工具 → 扫描仪工作站」。devices。SANE 实际发现、能力查询、单/批扫描、转成可编辑页面。测试使用虚拟外部扫描命令。Windows WIA 提供设备默认的单页转移和可查询的 DPI。。系统未配实体扫描仪。WIA/TWAIN、macOS 原生接口、eSCL、扫描区域控制、自动照片分割与进纸选项需设备或驱动支持。WIA 未实机验证。 | pending |  |
| HIST-0.2-27 | history | [功能完成清单.md:27](../功能完成清单.md) | 部分实现。「标记所选占用区」「智能装箱」。workspace_views、layout、tools。按元素外接矩形设置页面的可保存避让区。。多边形精确装箱、各纸张剩余多区域方案比较和锁定元素继续二次装箱待实现。 | pending |  |
| HIST-0.2-28 | history | [功能完成清单.md:28](../功能完成清单.md) | 部分实现。「可变数据合并」「导出多格式 ZIP」。batch、exports。文本、富文本、表格、图片、二维码、条码、份数、空值策略及同名记录成组导出。。可在合并前复核并编辑前 250 条，双击表头重命名字段。字段映射表达式、条件样式与模板、失败记录级重试和按日期格式转换尚未实现。 | pending |  |
| HIST-0.2-29 | history | [功能完成清单.md:29](../功能完成清单.md) | 部分实现。「图片处理」「视图 → 加工前后对照」。imageops、tools。新增色温、曝光、RGB、自动对比度、文档背景清理、自适应二值化、可排序 JSON 参数栈。可选 OpenCV 纠偏和手输四点。。控制点画布、亮度直方图、曲线、白平衡、滑块对比、自动文档边缘和扫描黑边处理仍待实现。 | pending |  |
| HIST-0.2-30 | history | [功能完成清单.md:30](../功能完成清单.md) | 部分实现。「PDF 结构工具」。pdf_tools。增固定页数/一级书签拆分、保留并重定位书签、元数据、裁白边、AES-256 加密、注释与表单扁平化。测试密码、裁切、保留文本。。「提取 PDF 内容」可按页把文字、图片和透明蒙版，以及文档附件导出 ZIP。书签可视编辑、有损压缩目标大小和视觉差异报告待实现。 | pending |  |
| HIST-0.2-31 | history | [功能完成清单.md:31](../功能完成清单.md) | 需要真实硬件验证。「手动双面打印」「三点仿射校准」「打印质量测试」。production_views、printing、render。正反分两次提交，支持翻面提示、反面反序与旋转。三点换算对相同纸张尺寸及纸类生效。软件测试几何和虚拟打印。。进出纸示意、多点拟合、纸盒/进纸方向档案及按盘自动换纸仍待实现。 | pending |  |
| HIST-0.2-32 | history | [功能完成清单.md:32](../功能完成清单.md) | 部分实现。「打印质量测试」生成矢量颜色/灰阶/线宽/小字号/双面对位模板。generators。支持自定义比例和强度档位。。颜色页采用 RGB 显示色块。原生 CMYK 色块、记录档案和厂商维护命令尚未实现。 | pending |  |
| HIST-0.2-33 | history | [功能完成清单.md:33](../功能完成清单.md) | 需要真实硬件验证。「打印」「打印机与队列」「打印历史」。printing。Qt 系统属性、设备上报能力和 CUPS 已有链路。软件测试混合页面和实际单位。。Windows 和 macOS 实际提交、真实纸盒与介质、边距、驱动二次缩放和打印尺寸需实测。设备分组、自动分单换纸和历史细筛待实现。 | pending |  |
| HIST-0.2-34 | history | [功能完成清单.md:34](../功能完成清单.md) | 部分实现。「栅格导出色彩配置」「ICC 软打样」「印前检查」。color、preflight。输出 ICC、意图、黑点与色域提示参数。印前报告可过滤并跳转到元素。。输入 ICC 手动覆盖、PDF 输出意图/字体报告、元素重叠判定、PDF/X 合规及自动修复尚未实现。 | pending |  |
| HIST-0.2-35 | history | [功能完成清单.md:35](../功能完成清单.md) | 已实现并通过测试。「导出」「导出多格式 ZIP」。render、raster、exports。SVG、按页/记录/分帖分组、命名、SHA-256 清单、多格式 ZIP、大幅面条带 PNG。测试视觉容差、矢量保留与校验值。。SVG 文字输出为路径。嵌入图像仍为位图。高 DPI 带目标 ICC 或其他大幅面格式仍有像素限制。并行导出、ZIP 逐文件质量估算、横向分块和导出后打开目录待实现。 | pending |  |
| HIST-0.2-36 | history | [功能完成清单.md:36](../功能完成清单.md) | 部分实现。「模板中心」「从项目/当前页创建模板」「项目快照」。storage、workspace_views。23 个内置预览，版本兼容，包内校验、内容去重、原子保存。。自定义模板缩略图目录、标签、批量模板包、历史差异与配置迁移工具待实现。 | pending |  |
| HIST-0.2-37 | history | [功能完成清单.md:37](../功能完成清单.md) | 部分实现。「批量工作流」「本地任务队列」「监听目录并转换 PDF」。batch、automation、production_views。支持 JSON 与步骤筛选、注册排版器、命名 ZIP、优先级、重试、恢复中断记录、稳定性检查与输出隔离。。监听明确启用且仅当前进程运行。多节点可视连线、暂停续跑、自动重试定时和失败节点状态恢复、实体打印自动提交尚未实现。 | pending |  |
| HIST-0.2-38 | history | [功能完成清单.md:38](../功能完成清单.md) | 部分实现。保留 v0.1.0 的三栏界面、双语和浅深色。新增导航搜索、参数折叠、布局保存与重置、页面总览和编辑入口。Qt Offscreen 验证。。多项目标签页、独立多显示器窗口、工具栏自定义、快捷键帮助及高级参数收藏尚未实现。 | pending |  |
| HIST-0.2-39 | history | [功能完成清单.md:39](../功能完成清单.md) | 部分实现。工具注册 Schema、渲染复用、引用素材快照、缩略图磁盘/内存配额、可取消任务与条带编码。。第三方插件管理器与兼容沙盒、完全异步大型素材模型、跨平台外部转换器隔离、预览过程性能分析待深化。 | pending |  |
| HIST-0.2-40 | history | [功能完成清单.md:40](../功能完成清单.md) | 已实现但需要进一步验证。CI、依赖锁、应用图标、构建脚本、Windows 关联与 Inno Setup 配置。Linux 实际构建结果见验收报告。。Windows 与 macOS 需要原生构建验证。实体打印扫描验收与平台设备状态见硬件指南。 | pending |  |
| F2-S427 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:427](../PRINT_STUDIO_MASTER_PLAN.md) | 照片 · 导入 JPEG/PNG/可用 HEIC，方向修正、九宫格、裁切/边距、保存重开、PDF/高 DPI 图片、打印入口 | pending |  |
| F2-S428 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:428](../PRINT_STUDIO_MASTER_PLAN.md) | 合版 · 310 页或更大 PDF、范围选择、2/4/8-up 和自定义、定尺、正反规则、页序及输出 | pending |  |
| F2-S429 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:429](../PRINT_STUDIO_MASTER_PLAN.md) | 书籍 · 非 4 倍数补白、骑马钉分帖、折页、正反、阅读重建、装订说明、独立输出 | pending |  |
| F2-S430 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:430](../PRINT_STUDIO_MASTER_PLAN.md) | 照片书 · 大量照片、分章、封面目录、跨页、编辑、转印刷拼版 | pending |  |
| F2-S431 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:431](../PRINT_STUDIO_MASTER_PLAN.md) | 海报 · 大幅面分片、独立重叠、拼接标记、区域重打及反向配准 | pending |  |
| F2-S432 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:432](../PRINT_STUDIO_MASTER_PLAN.md) | 自由排版 · 富文本/表格/路径/图片/PDF/二维码/遮罩/渐变，变换、吸附、撤销、保存恢复 | pending |  |
| F2-S433 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:433](../PRINT_STUDIO_MASTER_PLAN.md) | 科研工程 · 批量对比组图、编号、比例尺、放大框、图例、TIFF/PDF/SVG、标定识别及物理尺寸 | pending |  |
| F2-S434 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:434](../PRINT_STUDIO_MASTER_PLAN.md) | 标签变量 · 大量记录、文字/图片/条码/份数、双面、复用纸张、逐记录输出 | pending |  |
| F2-S435 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:435](../PRINT_STUDIO_MASTER_PLAN.md) | 归档 · 多目录、容量分组、光盘封面、目录及 SHA-256 | pending |  |
| F2-S436 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:436](../PRINT_STUDIO_MASTER_PLAN.md) | 扫描处理 · 裁切/纠偏/透视/净化、正反交错、可选多语 OCR、可搜索 PDF | pending |  |
| F2-S437 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:437](../PRINT_STUDIO_MASTER_PLAN.md) | 自动化 · 节点分支、图像处理、排版、变量合并、命名、取消、中断恢复、重复防护 | pending |  |
| F2-S438 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:438](../PRINT_STUDIO_MASTER_PLAN.md) | 项目模板 · 多项目/跨素材、模板包、快照、历史版本及旧项目迁移 | pending |  |
| F2-S439 | 0.9.0 | [PRINT_STUDIO_MASTER_PLAN.md:439](../PRINT_STUDIO_MASTER_PLAN.md) | 印前设备 · 页面盒、分辨率、字体、ICC、出血、校准、虚拟打印几何、虚拟扫描 | pending |  |
| EDITOR-PRINT | 0.3.0 | [PRINT_STUDIO_MASTER_PLAN.md:1](../PRINT_STUDIO_MASTER_PLAN.md) | 独立的非打印对象、旋转锚点和可复用对象母版 | verified | 实际 PDF 和预览像素及路径检查通过 · 母版复用对象，页面属性继承另待实现 |
| ARCHIVE-VOLUMES | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:1](../PRINT_STUDIO_MASTER_PLAN.md) | 按容量分卷生成可编辑索引及 SHA-256 清单 | verified | 实文件哈希、卷容量和 PDF 文本通过 |
| PDF-BOOKMARKS | 0.4.0 | [PRINT_STUDIO_MASTER_PLAN.md:1](../PRINT_STUDIO_MASTER_PLAN.md) | 编辑多级书签及目标页，保留 PDF 原正文 | verified | 嵌套书签与源 PDF 保留通过 |
| DOCEDIT-P0 | rc.1 后续 | rc.1 后续用户需求 | DOCX 基础文字与段落编辑、文本框、保存重开和可搜索输出。 | partial | DOCX、TXT 导入解析及样式继承 3 项已通过。端到端依赖未齐。 DOCX 图片、编号、主题字体、跨页块、字体嵌入、DOCX 回写和原件随包携带待完成。 |
| PERF-RC-COMPARE | rc.1 后续 | rc.1 后续用户需求及历史 A5/E1 | 比较 310 页 PDF 合版及 1200 DPI A4 PNG，定位并修复回归。 | partial | 基准脚本语法及 Ruff 检查通过。未执行两版性能测量。 缺少 PyMuPDF、qrcode 和 0.2.0 原始源码包。仍需获得同环境对照和热点证据。 |
