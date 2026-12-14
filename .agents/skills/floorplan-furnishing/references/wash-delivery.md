# 生成离线洗图对照页

由 Agent 读图并执行。用户可以直接说“把门口和窗边的图做成雨后傍晚，树、窗框和石径不动”。若只要文字，直接按[洗图流程](render-washing.md)回答即可。脚本在本地整理图片、检查版本、生成文件，不会调用在线图像服务。

## 1. 选择原图

在技能目录运行，路径可改成实际项目的绝对路径。使用 Python 3.10+ 和 Pillow。单张 PNG、JPEG、WebP 或同版渲染目录二选一。

```sh
python scripts/design.py --wash-draft work/v1 work/wash.json
```

```sh
python scripts/design.py --wash-draft work/window.jpg work/window.json
```

目录模式读取 plan.json 中列出的庭院或景观机位及同名 PNG。未配置机位时尝试 overview.png。查看跳过提示，核对照片朝向、机位名称和缺图原因。多张独立图可分别建草稿后合并 views，重设不重复的 id 并校对相对路径。把同一目录中的旧版图排除。草稿和每轮输出都用新路径。

## 2. 逐张读图、补全草稿

编辑草稿里的 views。仅保留本次委托的机位和套数，支持单机位单套。所有图片路径以草稿文件所在文件夹为基准。保留原始文件与草稿，输出页可独立移动。

| 字段 | 填写方式 |
|---|---|
| id、label、image、sha256 | 稳定短 ID、真实机位名、原图路径和脚本计算的文件摘要。原图有变就重新建草稿和看图。 |
| type、style、settings | type 选 interior、exterior、detail、aerial、topdown 或 cutaway。另两个可选项写中文风格和实际操作建议。 |
| checks | 至少一项。每项用 location、issue、action 记录位置、观察、处理。 |
| variants | 每套含唯一 id、label、中文 reason 及可独立使用的英文 prompt。默认 clear、autumn、mood，可按需删改。微调后保存最终实际使用的整段 prompt。 |
| toggles | 适合本画面的英文微调句数组。页面勾选只影响复制文本。 |
| variants 中的 result | 尚未出图就省略。出图后先只填实际图像路径，如 `{"image":"trial/seat.png"}`。 |

## 3. 成图与核验

需要成图时，使用已选机位原图和对应的整段提示词进行参考图编辑，保存原始返回文件。先生成复查页。

```sh
python scripts/design.py --wash work/wash.json work/proof
```

打开 work/proof/index.html，逐张目视比对。首次登记的 AI 图为“待复核”。复核后，把该机位该套 manifest.json 里 result 下的 sha256、source_sha256、prompt_sha256 三项复制到草稿同一 result，沿用实际图片路径。新增 verdict（通过或退回）和 note（实际检查结果及偏差）。换图或改提示词后清除旧 result，按新实际产物重新复核。尺寸检查只允许约一像素的取整差异，无法判断画面内容。关键定位漂移时必须退回。

仅交提示词可直接跳到下方命令。最终导出时使用未占用的目录。

```sh
python scripts/design.py --wash work/wash.json work/v1/wash
```

交付整个 wash 文件夹。index.html 可离线切换机位、查看对照、复制提示词，prompts.md 汇总原图与方案，manifest.json 记录图片和提示词摘要。每个机位目录保留 source 原图、逐套 TXT 和已经生成的 AI 图。页面显示实际像素。复核通过的图才可作为推荐成片。

已有庭院复核页时，完成上述导出后重新运行 `python scripts/garden_review.py work/v1`。有旧版对照时保留原参数 `--previous work/v0`。重新生成方案比选页时也会自动列出各方案已有的洗图入口。复改时换用新的输出目录，并保留未变机位的对应证据。
