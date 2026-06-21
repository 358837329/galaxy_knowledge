# 欧瑞博物模型（OTSL）完整设计文档

## 修改记录

|版本|修改人|修改时间|修改内容|
|---|---|---|---|
|V1\.11|黄奇耀|2026\-06\-01|补充单个能力字段定义、单个设备字段定义、设备类型与设备子类型定义；统一设备结构字段命名为 `deviceType` 和 `subDeviceType`。|
|V1\.12|何海亮|2026\-06\-08|1、普通灯的子类型从Light修改成OnOffLight；<br>2、增加9款要接入的开关的物模型。|
|V1\.13|何海亮|2026\-06\-08|1、所有profile的model修改成modelId；<br>2、增加5款窗帘的物模型<br>3、增加S350L和V180 Pro的物模型|
|V1\.14|何海亮|2026\-06\-09|1、转换公式在downlink里面填写的是encodeExpr，在uplink里面填写的是decodeExpr。<br>2、同时灯的开关的Mapping从写属性调整成cmd|







---

## 命名规范（全局约束）



为保证全链路一致性，**所有 JSON 字段名统一使用 lowerCamelCase（小驼峰）**，标识值约定如下：



|类别|命名风格|示例|
|---|---|---|
|JSON 字段名（key）<br>|lowerCamelCase|`dataType`, `sceneSupported`, `capMappings`|
|Cap 标识 `pid` 值<br>|UpperCamelCase|`Power`, `ColorTemp`, `TransitionOnTime`|
|模板/Profile/Mapping ID 值|点分大写|`ORV.LIGHT.CCT`, `ORV.SW.1K`, `MAP.Power.ZB.Std`|
|i18n key 值|点分小驼峰|`cap.transitionOnTime`, `device.light.cct`|
|协议常量值|原协议规范保持|ZCL `0x0006`, UART `0xAA`|



---



## 目录



1. 设计目标与全链路架构  

2. 核心概念模型与关键约束  

3. Mapping 多实现机制  

4. pid ↔ capId 映射表机制  

5. deviceId 与端点映射机制  

6. ZigBee 设备入网流程（newDeviceFound 批量，deviceCreate 含 endpoint、mac 与 capMappings）  

7. 嵌入式端内存优化策略  

8. 无代码协议转换引擎  

9. JSON 文件描述字段规范  

10. 全局原子能力池 caps\.json（附中文注释）  

11. pid ↔ capId 映射表 capIdMap\.json  

12. 设备模板（灯 \+ 开关新端点模型：继电器视为灯）  

13. Profile 与 Mapping 绑定示例  

14. 14 款色温灯 / 调光灯 Profile 实例化  

15. 开关型号 Profile 实例化（继电器使用 Power）  

16. modelRegistry 注册中心  

17. Mapping 池完整配置（ZigBee 标准）  

18. 多语言包（i18n/zh\-CN）  

19. 通信报文规范  

20. APP 端渲染与交互规范  

21. 落地路线与风险  

22. 设计闭环对照表  

---



## 设计目标与全链路架构



### 1\.1 设计目标



|目标|实现手段|
|---|---|
|设备原子化、组合化|Cap Pool \+ Template|
|同类多型号参数差异|Profile\.overrides / defaults|
|同 Cap 不同协议差异|Mapping 多实例 \+ Profile\.capMappings|
|多协议（ZigBee / UART）|Mapping 按 \(pid × protocol\) 池化|
|无代码接入新设备/型号/厂商|仅下发 Template / Profile / Mapping JSON|
|配置可读|全链路只用字符串 pid，每个 JSON 含 description|
|MCU 高效转换|UART 帧用 capId，CapIdMap 统一映射|
|灵活按键归属|Keys 复合能力，面板 ep1 携带 Keys|
|开关继电器建模为灯|继电器端点使用 Light 类型，拥有 Power \+ PowerOnState 能力|
|多语言 / 多区域|i18n key \+ 语言包|
|上层屏蔽端点|每端点独立 deviceId|
|设备入网零运维|modelId 自动识别 \+ 云端实例化 \+ 推送广播（含 mapping）|
|设备查找|系统级 FindDevice|
|断电记忆|PowerOnState|
|缓亮 / 缓灭|TransitionOnTime / TransitionOffTime 两个独立能力|
|按键事件情景触发|KeyPress 事件，Keys 配置|



### 1\.2 全链路架构



```Plain Text
┌──────────────────────────────────────────────────────┐
│ APP / 第三方平台（仅使用 pid 字符串）                  │
└──────────────────────┬───────────────────────────────┘
                       │ MQTT / HTTPS
┌──────────────────────▼───────────────────────────────┐
│ 云端 OTSL Config Center                              │
│  ├ caps.json          (Cap 元定义，带中文注释)         │
│  ├ capIdMap.json      (pid ↔ capId 映射)              │
│  ├ templates/         (品类模板)                      │
│  ├ profiles/          (型号实例，含 capMappings)      │
│  ├ mappings/          (Mapping 池)                    │
│  └ modelRegistry/     (modelId ↔ profileId)          │
└──────────────────────┬───────────────────────────────┘
                       │ MQTT (OTSL, pid only)
┌──────────────────────▼───────────────────────────────┐
│ Gateway / OTSL Runtime                               │
│  CapIdMap | MappingPool | EndpointMap                │
│  + ZigBee 入网管理                                   │
└─┬────────────┬───────────────────────┬──────────────┘
  │ ZigBee 3.0 │                       │ UART 私有
┌─▼──────────┐                     ┌───▼───────────┐
│ ZigBee 设备│                     │ MCU（按 capId) │
└────────────┘                     └───────────────┘
```



---



## 核心概念模型与关键约束



|层|名称|主键|说明|
|---|---|---|---|
|L0|CapIdMap|pid|pid ↔ capId 双向映射|
|L1|Capability|pid|原子能力元定义，带中文注释|
|L2|Mapping|mappingId|\(pid, protocol\) 的具体协议实现|
|L3|Template|templateId|品类骨架，引用 pid 列表|
|L4|Profile|profileId|型号实例，绑定 mappingId，含 defaults|
|L5|Device|deviceId|真实设备实例，每端点一个，含 parentId|



### 关键约束

1. 每个 Cap 绑定唯一 pid 与全局唯一 capId；报文仅携带 pid  

2. 已发布的 \(pid, capId\) 关系永不变更  

3. 同一 \(pid, protocol\) 的 Mapping 仅可存在一个 `default:true`  

4. Profile 显式指定的 mappingId 优先级最高  

5. 子设备的 `parentId` 为入网时上报该设备的网关 deviceId  

6. deviceCreate 下发时必须携带每个能力对应的 mappingId（`capMappings`）  

7. 系统级能力（FindDevice / Online）构建期自动注入

---



## Mapping 多实现机制



### 解析优先级

```Plain Text
1. Profile.capMappings[pid].mappingId     ← 型号显式指定（最高）
2. Template.capMappings[pid].mappingId    ← 品类默认
3. MappingPool 中 (pid, protocol, default=true)
4. 不命中 → 错误
```



云端在生成 deviceCreate 时，会按照此优先级为每个能力确定 mappingId 并填入 `capMappings`。



---



## pid ↔ capId 映射表机制



capId 分段：



|段位|范围|用途|
|---|---|---|
|通用能力|0x0001–0x00FF|官方保留|
|行业能力|0x0100–0x0FFF|官方保留|
|厂商扩展|0x1000–0x7FFF|第三方申请|
|私有/调试|0x8000–0xFFFF|不上云|



---



## deviceId 与端点映射机制



- 每端点一个独立 deviceId

- 报文只用 deviceId，不携带 ep（后端维护映射）

- EndpointMap 本地双 Bank \+ CRC 保存

- deviceCreate 已包含 endpoint 字段，网关据此建立映射

---



## ZigBee 设备入网流程（newDeviceFound 批量，deviceCreate 含 endpoint、mac 与 capMappings）



### 6\.1 设计原则



1\. **批量发现**：\`newDeviceFound\` 数组上报，每项只含 \`modelId\` 和 \`mac\`。  

2\. **deviceCreate 包含全部实例化信息**：云端根据 modelId 找到 Profile，展开端点设备，为每个设备填充 \`endpoint\`、\`mac\` 以及 \`**capMappings\`**（每个 pid 对应确定的 mappingId），网关可直接使用，无需再查池。  

3\. **开关继电器建模为灯**：继电器端点使用 \`Light\` 类型，\`Power\` \+ \`PowerOnState\`。  

4\. **失败兜底**：modelId 未注册走兜底匹配并标记。



### 6\.2 入网时序



```Plain Text
APP ──① 开放入网──► GW ──② permitJoin=180s──► ZB
                   ◄──③ Association ────────┘
                   ──④ ZDO Active EP──────► ZB
                   ◄──⑤ EP List──────────┘
                   ──⑥ 读 EP1 Basic (0x0004/0x0005)
                   ◄──⑦ modelId + manuf
                   ──⑧ newDeviceFound─────► Cloud
                       [{modelId, mac}]
                   ⑨ 云端查询 registry → Profile
                       为每个端点生成 device
                       注入 endpoint, mac, capMappings
                   ◄──⑩ deviceCreate ────── Cloud
                       [{deviceId, parentId, mac, endpoint,
                         capMappings: {pid: mappingId}, ...}]
                   ⑪ 网关建 EndpointMap，订阅 MQTT
                   ⑫ deviceAdded ──► APP
```



### 6\.3 步骤⑧ 报文 newDeviceFound



```JSON
{
  "msgType": "newDeviceFound",
  "gatewayId": "GW-OFFICE-01",
  "devices": [
    {
      "mac": "00:0d:6f:00:0a:1b:2c:3d",
      "modelId": "872bb12d20af472f865105c5f4dc9223"
    },
    {
      "mac": "00:0d:6f:00:1a:2b:3c:4e",
      "modelId": "cd2615bafa7d405585f816365c23bbd2"
    }
  ],
  "timestamp": 1737000000,
  "msgId": "found-2025-001"
}
```



### 6\.4 步骤⑩ deviceCreate 报文（包含 capMappings）



以下示例为模型 \`cd2615bafa7d405585f816365c23bbd2\`（经典 C1 三开）生成 4 个虚拟设备。每个设备均携带 \`mac\`、\`endpoint\` 以及 \`**capMappings\`**，明确每个原子能力本次使用的 mappingId。



```JSON
{
  "msgType": "deviceCreate",
  "gatewayId": "GW-OFFICE-01",
  "devices": [
    {
      "deviceId": "DEV-SW-3K-PANEL-001",
      "parentId": "GW-OFFICE-01",
      "mac": "00:0d:6f:00:1a:2b:3c:4e",
      "profileId": "ORV.SW.C1.3K",
      "modelId": "cd2615bafa7d405585f816365c23bbd2",
      "manufacturer": "ORVIBO",
      "protocol": "zigbee",
      "endpoint": 1,
      "subCategory": "KeyPanel",
      "capabilities": {
        "Keys": {
          "keyCount": 3,
          "keys": [
            {"index": 0, "nameI18n": "device.key.n1"},
            {"index": 1, "nameI18n": "device.key.n2"},
            {"index": 2, "nameI18n": "device.key.n3"}
          ]
        }
      },
      "capMappings": {
        "Keys": "MAP.Keys.ZB.Std"
      }
    },
    {
      "deviceId": "DEV-SW-3K-RELAY1-001",
      "parentId": "GW-OFFICE-01",
      "mac": "00:0d:6f:00:1a:2b:3c:4e",
      "profileId": "ORV.SW.C1.3K",
      "modelId": "cd2615bafa7d405585f816365c23bbd2",
      "manufacturer": "ORVIBO",
      "protocol": "zigbee",
      "endpoint": 2,
      "subCategory": "Light",
      "nameI18n": "device.relay.n1",
      "capabilities": {
        "Power": false,
        "PowerOnState": "keep"
      },
      "capMappings": {
        "Power": {
        "path": "MAP.Power.ZB.Std",
        "capId": 16
        },
        "PowerOnState": {
        "path": "MAP.PowerOnState.ZB.Std",
        "capId":22
      }
    },
    {
      "deviceId": "DEV-SW-3K-RELAY2-001",
      "parentId": "GW-OFFICE-01",
      "mac": "00:0d:6f:00:1a:2b:3c:4e",
      "profileId": "ORV.SW.C1.3K",
      "modelId": "cd2615bafa7d405585f816365c23bbd2",
      "manufacturer": "ORVIBO",
      "protocol": "zigbee",
      "endpoint": 3,
      "subCategory": "Light",
      "nameI18n": "device.relay.n2",
      "capabilities": {
        "Power": false,
        "PowerOnState": "keep"
      },
      "capMappings": {
        "Power": {
        "path": "MAP.Power.ZB.Std",
        "capId": 16
        },
        "PowerOnState": {
        "path": "MAP.PowerOnState.ZB.Std",
        "capId":22
      }
    },
    {
      "deviceId": "DEV-SW-3K-RELAY3-001",
      "parentId": "GW-OFFICE-01",
      "mac": "00:0d:6f:00:1a:2b:3c:4e",
      "profileId": "ORV.SW.C1.3K",
      "modelId": "cd2615bafa7d405585f816365c23bbd2",
      "manufacturer": "ORVIBO",
      "protocol": "zigbee",
      "endpoint": 4,
      "subCategory": "Light",
      "nameI18n": "device.relay.n3",
      "capabilities": {
        "Power": false,
        "PowerOnState": "keep"
      },
     "capMappings": {
        "Power": {
        "path": "MAP.Power.ZB.Std",
        "capId": 16
        },
        "PowerOnState": {
        "path": "MAP.PowerOnState.ZB.Std",
        "capId":22
      }
    }
  ]
}
```



\> **关键说明**：  

> - `capMappings` 是一个对象，键为 pid，值为 mappingId。网关收到后直接建立 pid → mapping 的绑定，无需再查找 Mapping Pool。  
> 
> - 该字段在 Profile 中有对应定义（若 Profile 未显式指定，云端按默认规则补齐），确保运行时零歧义。
> 
> 



---



## 嵌入式端内存优化策略



```Plain Text
Flash:
  capIdMap.bin     (~1KB)
  caps.bin         (~12KB)
  mappings.bin     (~24KB)
  endpointMap.bin  (双 Bank, ~4KB)

RAM 常驻 (<8KB): CapIdMap / DefaultMappingTable / ProfileBindings / EndpointMap
RAM LRU (8KB): Mapping 字节码缓存
```



---



## 无代码协议转换引擎



- Mapping 主键 `mappingId`，标 `pid`/`protocol`/`default`

- `capId('Pid')` 占位符加载期固化为常量

- 安全：云端预编译字节码 \+ 沙箱执行

---



## JSON 文件描述字段规范



每个 JSON 顶层必须含 `description`，校验规则：

- 非空、长度 ≥ 8  

- 不能为 “TODO” 等占位符

---



## 全局原子能力池 caps\.json（附中文注释）



每个能力附带 `comment` 中文说明。

### 单个能力字段定义

单个能力以 `pid` 作为上层唯一能力标识。APP、桌面、语音、云端控制和状态上报均使用 `deviceId + pid + value` 表达设备能力，不向上层暴露 `capId`、endpoint、ZCL、串口帧等底层细节。

|字段|类型|必填|定义|
|---|---|---|---|
|`pid`|string|是|能力唯一标识，上层控制、查询、状态上报均使用该字段。命名采用 UpperCamelCase，如 `Power`、`ColorTemp`。|
|`type`|enum|是|能力类型：`property` 属性、`command` 命令、`event` 事件、`composite` 复合能力。|
|`access`|enum|条件必填|属性能力访问权限。`r` 只读，`w` 只写，`rw` 可读写；仅 `type=property` 时使用。|
|`dataType`|enum|是|能力值类型，如 `bool`、`uint8`、`uint16`、`int8`、`float`、`enum`、`bitmap`、`struct`、`array`。|
|`range`|object|否|数值范围，包含 `min`、`max`，仅数值类型使用。|
|`step`|number|否|数值调节步进，如温度 `0.5`。|
|`unit`|string|否|单位，如 `%`、`K`、`ms`、`℃`、`lux`。|
|`values`|array|条件必填|枚举值列表，仅 `dataType=enum` 时使用。|
|`fields`|object|条件必填|结构体字段定义，仅 `dataType=struct` 时使用。|
|`itemSchema`|object/string|条件必填|数组元素定义，仅 `dataType=array` 或复合能力使用。|
|`default`|any|否|默认值，必须符合 `dataType`、`range`、`values` 等约束。|
|`system`|bool|否|是否系统能力，如 `FindDevice`、`Online`。|
|`sceneSupported`|bool|是|是否支持被场景使用。|
|`scheduleSupported`|bool|是|是否支持被定时/日程使用。|
|`descI18n`|string|是|能力名称多语言 key，如 `cap.power`。|
|`comment`|string|是|中文说明，用于解释能力语义和使用约束。|



```JSON
{
  "description": "OTSL 全局原子能力池：定义跨品类可复用最小能力单元。Template/Profile/Mapping 均通过 pid 引用。每个能力附带中文注释。",
  "schemaVersion": "1.10",
  "capabilities": [
    { "pid": "FindDevice", "type": "command", "dataType": "bool", "system": true,
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.findDevice",
      "comment": "查找设备：下发后设备本地响铃/闪烁，帮助用户定位设备。" },
    { "pid": "Online", "type": "property", "access": "r", "dataType": "bool", "system": true,
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.online",
      "comment": "设备在线状态，只读。" },

    { "pid": "Power", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.power",
      "comment": "开关：布尔型，控制灯具/继电器电源通断。" },
    { "pid": "Brightness", "type": "property", "access": "rw", "dataType": "uint8",
      "range": { "min": 1, "max": 100 }, "unit": "%",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.brightness",
      "comment": "亮度：1~100% 无级调节，适用于调光灯。" },
    { "pid": "ColorTemp", "type": "property", "access": "rw", "dataType": "uint16",
      "range": { "min": 2700, "max": 6500 }, "unit": "K",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.colorTemp",
      "comment": "色温：单位开尔文(K)，2700~6500K（暖白到冷白）。" },
    { "pid": "ColorRGB", "type": "property", "access": "rw", "dataType": "struct",
      "fields": { "r": "uint8", "g": "uint8", "b": "uint8" },
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.colorRgb",
      "comment": "彩灯颜色：RGB 888 结构体。" },
    { "pid": "ColorMode", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["white", "color"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.colorMode",
      "comment": "色彩模式：white=白光模式（色温可调），color=彩光模式。" },
    { "pid": "LightScene", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["reading", "relax", "movie", "party", "night"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.lightScene",
      "comment": "灯光场景：预设阅读/休闲/观影/派对/夜灯模式。" },
    { "pid": "PowerOnState", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["on", "off", "keep"], "default": "keep",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.powerOnState",
      "comment": "断电记忆：来电后状态。on=强制开，off=强制关，keep=保持断电前状态。" },
    { "pid": "TransitionOnTime", "type": "property", "access": "rw", "dataType": "uint16",
      "range": { "min": 0, "max": 10000 }, "unit": "ms", "default": 2000,
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.transitionOnTime",
      "comment": "缓亮时长：开灯时亮度渐变上升的时间，单位毫秒，默认 2 秒。" },
    { "pid": "TransitionOffTime", "type": "property", "access": "rw", "dataType": "uint16",
      "range": { "min": 0, "max": 10000 }, "unit": "ms", "default": 2000,
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.transitionOffTime",
      "comment": "缓灭时长：关灯时亮度渐变下降的时间，单位毫秒，默认 2 秒。" },

    { "pid": "Relay", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.relay",
      "comment": "继电器回路（保留能力）。通常开关继电器已统一使用 Power 能力。" },
    { "pid": "LedIndicator", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["off", "follow", "reverse", "alwaysOn"],
      "sceneSupported": true, "scheduleSupported": false,
      "descI18n": "cap.ledIndicator",
      "comment": "指示灯模式（保留）。" },
    { "pid": "Keys", "type": "composite", "dataType": "array",
      "itemSchema": {
        "index": "uint8", "nameI18n": "string",
        "events": ["single", "double", "long", "longRelease"],
        "binding": "bindingRule"
      },
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.keys",
      "comment": "面板按键定义：描述开关面板按键数量、名称及支持的事件类型。纯配置，不上报事件。" },
    { "pid": "KeyPress", "type": "event", "dataType": "struct",
      "fields": { "keyIndex": "uint8", "event": "enum:single|double|long|longRelease" },
      "sceneSupported": true, "scheduleSupported": false,
      "descI18n": "cap.keyPress",
      "comment": "按键事件：运行时上报具体按键动作。可被情景模式引用。与 Keys 配置配合使用。" },
    { "pid": "KeyBinding", "type": "property", "access": "rw", "dataType": "array",
      "itemSchema": "bindingRule",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.keyBinding",
      "comment": "按键绑定：定义按键事件到目标设备/能力的联动规则。" },

    { "pid": "FanSpeed", "type": "property", "access": "rw", "dataType": "uint8",
      "range": { "min": 0, "max": 100 }, "unit": "%",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.fanSpeed", "comment": "风扇风速。" },
    { "pid": "FanMode", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["normal", "natural", "sleep"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.fanMode", "comment": "风扇模式。" },
    { "pid": "FanOscillate", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.fanOscillate", "comment": "摆头开关。" },
    { "pid": "FanTimer", "type": "property", "access": "rw", "dataType": "uint16",
      "range": { "min": 0, "max": 1440 }, "unit": "min",
      "sceneSupported": false, "scheduleSupported": true,
      "descI18n": "cap.fanTimer", "comment": "风扇定时关机。" },

    { "pid": "CurtainPosition", "type": "property", "access": "rw", "dataType": "uint8",
      "range": { "min": 0, "max": 100 }, "unit": "%",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.curtainPosition", "comment": "窗帘位置。" },
    { "pid": "CurtainAction", "type": "command", "dataType": "enum",
      "values": ["open", "close", "stop"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.curtainAction", "comment": "窗帘动作。" },
    { "pid": "CurtainAngle", "type": "property", "access": "rw", "dataType": "int8",
      "range": { "min": 0, "max": 180 }, "step": 30, "unit": "°",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.curtainAngle", "comment": "叶片角度：0~180°，步距30°；实际范围随帘类/型号（百叶帘0~180、香格里拉0~90、梦幻帘0~170），见 Profile.rangeByType。" },
    { "pid": "CurtainReverse", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.curtainReverse", "comment": "电机转向（方向反转）。ZigBee 写 Window Covering Mode 属性 0x0017 bit0。" },
    { "pid": "CurtainType", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["rollerShade", "venetianBlind", "zebraBlind", "shangrila", "dreamCurtain", "sliding"],
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.curtainType", "comment": "窗帘帘类：rollerShade卷帘/venetianBlind百叶帘/zebraBlind斑马帘/shangrila香格里拉帘/dreamCurtain梦幻帘/sliding开合帘。部分管状电机可在四种间设置，设置后功能不同。" },
    { "pid": "CurtainPanelWidth", "type": "property", "access": "rw", "dataType": "int8",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.curtainPanelWidth", "comment": "窗帘叶片宽度" },
    { "pid": "CurtainLimitSet", "type": "command", "dataType": "enum",
      "values": ["setOpenLimit", "setCloseLimit", "clearLimit"],
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.curtainLimitSet", "comment": "窗帘限位设置：setOpenLimit设上限/setCloseLimit设下限/clearLimit清除。ZigBee 厂商自定义命令。" },
    { "pid": "CurtainMicroAdjust", "type": "command", "dataType": "enum",
      "values": ["up", "down"],
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.curtainMicroAdjust", "comment": "窗帘微调：up微调上/down微调下（斑马帘等）。ZigBee 厂商自定义命令。" },

    { "pid": "AirConMode", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["cool", "heat", "fan", "dry", "auto", "quickHeat"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.airConMode", "comment": "空调模式：cool制冷/heat制热/fan通风/dry除湿/auto自动/quickHeat快速制热（HVAC 0x0C05）。" },
    { "pid": "TargetTemp", "type": "property", "access": "rw", "dataType": "float",
      "range": { "min": 16, "max": 32 }, "step": 0.5, "unit": "℃",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.targetTemp", "comment": "设定温度。" },
    { "pid": "CurrentTemp", "type": "property", "access": "r", "dataType": "float", "unit": "℃",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.currentTemp", "comment": "当前温度。" },
    { "pid": "AirConFanSpeed", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["auto", "low", "mid", "high", "turbo"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.airConFanSpeed", "comment": "空调风速。" },
    { "pid": "SwingMode", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["off", "vertical", "horizontal", "both"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.swingMode", "comment": "摆风模式。" },
    { "pid": "EcoMode", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.ecoMode", "comment": "节能模式。" },

    { "pid": "HeatingMode", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["manual", "auto", "eco", "holiday"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.heatingMode", "comment": "地暖模式。" },
    { "pid": "HeatingWaterTemp", "type": "property", "access": "r", "dataType": "float", "unit": "℃",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.heatingWaterTemp", "comment": "地暖水温。" },
    { "pid": "ChildLock", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.childLock", "comment": "童锁。" },
    { "pid": "WaterTemp", "type": "property", "access": "rw", "dataType": "float",
      "range": { "min": 35, "max": 75 }, "step": 1, "unit": "℃",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.waterTemp", "comment": "热水器水温。" },
    { "pid": "WaterMode", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["normal", "eco", "fast", "sterilize"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.waterMode", "comment": "热水器模式。" },
    { "pid": "WaterRemain", "type": "property", "access": "r", "dataType": "uint8", "unit": "%",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.waterRemain", "comment": "剩余热量。" },
    { "pid": "FreshAirMode", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["auto", "manual", "sleep", "strong"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.freshAirMode", "comment": "新风模式。" },
    { "pid": "FreshAirSpeed", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["low", "mid", "high"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.freshAirSpeed", "comment": "新风风量。" },
    { "pid": "FilterLife", "type": "property", "access": "r", "dataType": "uint8", "unit": "%",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.filterLife", "comment": "滤网寿命。" },
    { "pid": "PM25", "type": "property", "access": "r", "dataType": "uint16", "unit": "μg/m³",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.pm25", "comment": "PM2.5。" },
    { "pid": "CO2", "type": "property", "access": "r", "dataType": "uint16", "unit": "ppm",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.co2", "comment": "CO2浓度。" },
    { "pid": "HeatExchange", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.heatExchange", "comment": "热交换。" },

    { "pid": "Motion", "type": "event", "dataType": "bool",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.motion", "comment": "移动事件。" },
    { "pid": "Presence", "type": "property", "access": "r", "dataType": "bool",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.presence", "comment": "存在状态。" },
    { "pid": "Illuminance", "type": "property", "access": "r", "dataType": "uint16", "unit": "lux",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.illuminance", "comment": "照度。" },
    { "pid": "PresenceDistance", "type": "property", "access": "r", "dataType": "uint16", "unit": "cm",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.presenceDistance", "comment": "人体距离。" },
    { "pid": "PresenceSensitivity", "type": "property", "access": "rw", "dataType": "uint8",
      "range": { "min": 1, "max": 10 },
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.presenceSensitivity", "comment": "灵敏度。" },
    { "pid": "ContactState", "type": "property", "access": "r", "dataType": "enum",
      "values": ["open", "closed"],
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.contactState", "comment": "门磁。" },
    { "pid": "TamperAlarm", "type": "event", "dataType": "bool",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.tamperAlarm", "comment": "防拆告警。" },
    { "pid": "Humidity", "type": "property", "access": "r", "dataType": "float", "unit": "%RH",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.humidity", "comment": "湿度。" },
    { "pid": "Temperature", "type": "property", "access": "r", "dataType": "float", "unit": "℃",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.temperature", "comment": "温度。" },

    { "pid": "SosAlarm", "type": "event", "dataType": "bool",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.sosAlarm", "comment": "SOS。" },
    { "pid": "SmokeAlarm", "type": "event", "dataType": "bool",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.smokeAlarm", "comment": "烟雾告警。" },
    { "pid": "SmokeDensity", "type": "property", "access": "r", "dataType": "uint16", "unit": "ppm",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.smokeDensity", "comment": "烟雾浓度。" },
    { "pid": "SelfTest", "type": "command", "dataType": "bool",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.selfTest", "comment": "自检。" },

    { "pid": "BatteryLevel", "type": "property", "access": "r", "dataType": "uint8", "unit": "%",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.batteryLevel", "comment": "电池电量。" },
    { "pid": "LowBattery", "type": "event", "dataType": "bool",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.lowBattery", "comment": "低电量告警。" },
    { "pid": "FaultAlarm", "type": "event", "dataType": "bitmap",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.faultAlarm", "comment": "故障告警。" },

    { "pid": "Anion", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.anion", "comment": "负离子杀菌开关：空调，HVAC 功能码 0x0332，0关(默认)/1开。" },
    { "pid": "AcFanAuto", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.acFanAuto", "comment": "空调自动风：true=自动(0x0C02=0)，false=按 AcFanLevel 无级。与 AcFanLevel 共编码到功能码 0x0C02。" },
    { "pid": "AcFanLevel", "type": "property", "access": "rw", "dataType": "uint8",
      "range": { "min": 1, "max": 100 }, "step": 1, "unit": "%",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.acFanLevel", "comment": "空调无级风速：1~100%，仅 AcFanAuto=false 生效；功能码 0x0C02 的 100~200 段(值-100)。" },
    { "pid": "SwingUpDown", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["off", "swing", "pos1", "pos2", "pos3", "pos4", "pos5"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.swingUpDown", "comment": "上下扫风：HVAC 功能码 0x0C08。off关/swing扫风/pos1~pos5固定位置1~5。" },
    { "pid": "SwingLeftRight", "type": "property", "access": "rw", "dataType": "enum",
      "values": ["off", "swing", "pos1", "pos2", "pos3", "pos4", "pos5"],
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.swingLeftRight", "comment": "左右扫风：HVAC 功能码 0x0C09。off关/swing扫风/pos1~pos5固定位置1~5。" },
    { "pid": "FanCoilCleanTime", "type": "property", "access": "rw", "dataType": "uint32",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.fanCoilCleanTime", "comment": "风盘清洁时间：HVAC 功能码 0x0C07，64 位时间戳（秒）。" },
    { "pid": "ZeroColdWater", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.zeroColdWater", "comment": "零冷水运行开关：HVAC 功能码 0x1804，0关/1开(默认)。" },
    { "pid": "ZeroColdWaterJog", "type": "property", "access": "rw", "dataType": "bool",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.zeroColdWaterJog", "comment": "零冷水点动开关：HVAC 功能码 0x180B，0关/1开。" },
    { "pid": "ZeroColdWaterDuration", "type": "property", "access": "rw", "dataType": "uint16",
      "range": { "min": 60, "max": 360 }, "step": 1, "unit": "min",
      "sceneSupported": false, "scheduleSupported": true,
      "descI18n": "cap.zeroColdWaterDuration", "comment": "零冷水工作时长：HVAC 功能码 0x1805，60~360min(默认60)；0xFFFF=永久运行。" },
    { "pid": "FreshAirVolume", "type": "property", "access": "rw", "dataType": "uint8",
      "range": { "min": 1, "max": 100 }, "step": 1, "unit": "%",
      "sceneSupported": true, "scheduleSupported": true,
      "descI18n": "cap.freshAirVolume", "comment": "新风设定风档：HVAC 功能码 0x0C22，1~100(默认50)手动风速。" },
    { "pid": "FilterReset", "type": "command", "dataType": "bool",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.filterReset", "comment": "新风滤网清洗重置：HVAC 功能码 0x0C25，写 1 触发（重置后运行时长清零）。" },
    { "pid": "CompressorFreq", "type": "property", "access": "rw", "dataType": "uint16",
      "range": { "min": 20, "max": 120 }, "step": 1, "unit": "Hz",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.compressorFreq", "comment": "压缩机频率：HVAC 功能码 0x045D，双向，20~120Hz（精度1Hz）。" },
    { "pid": "EnergyStat", "type": "property", "access": "r", "dataType": "uint32", "unit": "kW·h",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.energyStat", "comment": "能耗统计上报：HVAC 功能码 0x045A，精度0.1kW·h（×10 传输）。" },
    { "pid": "OutdoorTemp", "type": "property", "access": "r", "dataType": "float", "unit": "℃",
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.outdoorTemp", "comment": "室外温度上报：HVAC 功能码 0x0454，×10 传输，范围-40~70℃。" },
    { "pid": "HostRunMode", "type": "property", "access": "r", "dataType": "uint8",
      "range": { "min": 0, "max": 14 },
      "sceneSupported": false, "scheduleSupported": false,
      "descI18n": "cap.hostRunMode", "comment": "主机运行模式上报（只读）：HVAC 功能码 0x043B，0~14 共 15 种状态（0制冷…14关机）。" }
  ]
}
```





---



## pid ↔ capId 映射表 capIdMap\.json



```JSON
{
  "description": "pid ↔ capId 双向映射表。云端/APP 只用 pid，网关/UART 按需使用 capId。已发布条目永不变更。",
  "schemaVersion": "1.4",
  "map": [
    {"pid":"FindDevice","capId":1},
    {"pid":"Online","capId":2},
    {"pid":"Power","capId":16},
    {"pid":"Brightness","capId":17},
    {"pid":"ColorTemp","capId":18},
    {"pid":"ColorRGB","capId":19},
    {"pid":"ColorMode","capId":20},
    {"pid":"LightScene","capId":21},
    {"pid":"PowerOnState","capId":22},
    {"pid":"TransitionOnTime","capId":23},
    {"pid":"TransitionOffTime","capId":24},
    {"pid":"Relay","capId":32},
    {"pid":"LedIndicator","capId":33},
    {"pid":"Keys","capId":34},
    {"pid":"KeyPress","capId":35},
    {"pid":"KeyBinding","capId":36},
    {"pid":"FanSpeed","capId":48},
    {"pid":"FanMode","capId":49},
    {"pid":"FanOscillate","capId":50},
    {"pid":"FanTimer","capId":51},
    {"pid":"CurtainPosition","capId":64},
    {"pid":"CurtainAction","capId":65},
    {"pid":"CurtainAngle","capId":66},
    {"pid":"CurtainReverse","capId":67},
    {"pid":"CurtainType","capId":68},
    {"pid":"CurtainPanelWidth","capId":69},
    {"pid":"CurtainLimitSet","capId":70},
    {"pid":"CurtainMicroAdjust","capId":71},
    {"pid":"AirConMode","capId":256},
    {"pid":"TargetTemp","capId":257},
    {"pid":"CurrentTemp","capId":258},
    {"pid":"AirConFanSpeed","capId":259},
    {"pid":"SwingMode","capId":260},
    {"pid":"EcoMode","capId":261},
    {"pid":"HeatingMode","capId":272},
    {"pid":"HeatingWaterTemp","capId":273},
    {"pid":"ChildLock","capId":274},
    {"pid":"WaterTemp","capId":288},
    {"pid":"WaterMode","capId":289},
    {"pid":"WaterRemain","capId":290},
    {"pid":"FreshAirMode","capId":304},
    {"pid":"FreshAirSpeed","capId":305},
    {"pid":"FilterLife","capId":306},
    {"pid":"PM25","capId":307},
    {"pid":"CO2","capId":308},
    {"pid":"HeatExchange","capId":309},
    {"pid":"Motion","capId":320},
    {"pid":"Presence","capId":321},
    {"pid":"Illuminance","capId":322},
    {"pid":"PresenceDistance","capId":323},
    {"pid":"PresenceSensitivity","capId":324},
    {"pid":"ContactState","capId":336},
    {"pid":"TamperAlarm","capId":337},
    {"pid":"Humidity","capId":352},
    {"pid":"Temperature","capId":353},
    {"pid":"SosAlarm","capId":368},
    {"pid":"SmokeAlarm","capId":384},
    {"pid":"SmokeDensity","capId":385},
    {"pid":"SelfTest","capId":386},
    {"pid":"BatteryLevel","capId":480},
    {"pid":"LowBattery","capId":481},
    {"pid":"FaultAlarm","capId":482},

    {"pid":"Anion","capId":262},
    {"pid":"AcFanAuto","capId":264},
    {"pid":"AcFanLevel","capId":265},
    {"pid":"SwingUpDown","capId":266},
    {"pid":"SwingLeftRight","capId":267},
    {"pid":"FanCoilCleanTime","capId":268},
    {"pid":"ZeroColdWater","capId":293},
    {"pid":"ZeroColdWaterJog","capId":294},
    {"pid":"ZeroColdWaterDuration","capId":295},
    {"pid":"FilterReset","capId":311},
    {"pid":"FreshAirVolume","capId":312},
    {"pid":"EnergyStat","capId":417},
    {"pid":"OutdoorTemp","capId":418},
    {"pid":"HostRunMode","capId":419},
    {"pid":"CompressorFreq","capId":420}
  ]
}
```





---



## 设备模板

\> \*\***系统能力自动注入**\*\*：构建期自动为每个 Template 注入 \`FindDevice\` 和 \`Online\`，无需显式声明。



### 12\.1 普通灯 templates/lightBasic\.json

```JSON
{
  "description":"普通灯（仅开关功能）品类模板：含 Power + PowerOnState 断电记忆。",
  "templateId":"ORV.LIGHT.BASIC","category":"Light","nameI18n":"device.light.basic","icon":"lightBasic",
  "endpoints":[{"ep":1,"deviceType":"Light","subDeviceType":"OnOffLight","caps":["Power","PowerOnState"]}]
}
```



### 12\.2 调光灯 templates/lightDim\.json

```JSON
{
  "description":"调光灯品类模板：含 Power/Brightness 控制 + PowerOnState 断电记忆 + TransitionOnTime/TransitionOffTime 渐变时长配置。",
  "templateId":"ORV.LIGHT.DIM","category":"Light","nameI18n":"device.light.dim","icon":"lightDim",
  "endpoints":[
    {"ep":1,"type":"Light","subCategory":"Light",
     "caps":["Power","Brightness","PowerOnState","TransitionOnTime","TransitionOffTime"]}
  ]
}
```



### 12\.3 色温灯 templates/lightCct\.json

```JSON
{
  "description":"色温灯品类模板：含 Power/Brightness/ColorTemp 控制 + PowerOnState 断电记忆 + TransitionOnTime/TransitionOffTime 渐变时长配置；色温范围与默认值在 Profile 中按型号声明。",
  "templateId":"ORV.LIGHT.CCT","category":"Light","nameI18n":"device.light.cct","icon":"lightCct",
  "endpoints":[
    {"ep":1,"type":"Light","subCategory":"Light",
     "caps":["Power","Brightness","ColorTemp","PowerOnState","TransitionOnTime","TransitionOffTime"]}
  ]
}
```



### 12\.4 全彩灯 templates/lightRgbw\.json

```JSON
{
  "description":"全彩灯（RGBW）品类模板：彩色 + 冷暖白 + 场景模式 + 断电记忆 + 渐变时长。",
  "templateId":"ORV.LIGHT.RGBW","category":"Light","nameI18n":"device.light.rgbw","icon":"lightRgbw",
  "endpoints":[
    {"ep":1,"type":"Light","subCategory":"Light",
     "caps":["Power","Brightness","ColorTemp","ColorRGB","ColorMode","LightScene",
             "PowerOnState","TransitionOnTime","TransitionOffTime"]}
  ]
}
```



### 12\.5 一键开关 templates/switch1k\.json



```JSON
{
  "description":"一键智能开关品类模板（新端点模型）：EP1 开关面板本体（1 按键），EP2 为 1 路继电器（deviceType=Relay，默认子类型 OnOffLight）。默认绑定按键 1 单击切换继电器 1。",
  "templateId":"ORV.SW.1K","category":"Switch","nameI18n":"device.switch.1key","icon":"switch1",
  "endpoints":[
    {"ep":1,"deviceType":"KeyPanel","subDeviceType":"OneKeyPanel","nameI18n":"device.panel",
     "caps":["Keys","KeyPress"],
     "capParams":{
       "Keys":{"keyCount":1,"keys":[{"index":0,"nameI18n":"device.key.n1"}]}
     }},
    {"ep":2,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n1","caps":["Power","PowerOnState"]}
  ],
  "defaultBinding":[
    {"trigger":"ep1.KeyPress[keyIndex=0].single",
     "action":{"type":"local","target":"ep2.Power","value":"toggle"}}
  ]
}
```







### 12\.6 两键开关 templates/switch2k\.json



```JSON
{
  "description":"两键智能开关品类模板（新端点模型）：EP1 开关面板本体（2 按键），EP2~EP3 为 2 路继电器（deviceType=Relay，默认子类型 OnOffLight）。默认绑定按键 i 单击切换继电器 i。",
  "templateId":"ORV.SW.2K","category":"Switch","nameI18n":"device.switch.2key","icon":"switch2",
  "endpoints":[
    {"ep":1,"deviceType":"KeyPanel","subDeviceType":"TwoKeyPanel","nameI18n":"device.panel",
     "caps":["Keys","KeyPress"],
     "capParams":{"Keys":{"keyCount":2,
       "keys":[{"index":0,"nameI18n":"device.key.n1"},
               {"index":1,"nameI18n":"device.key.n2"}]}}},
    {"ep":2,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n1","caps":["Power","PowerOnState"]},
    {"ep":3,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n2","caps":["Power","PowerOnState"]}
  ],
  "defaultBinding":[
    {"trigger":"ep1.KeyPress[keyIndex=0].single","action":{"type":"local","target":"ep2.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=1].single","action":{"type":"local","target":"ep3.Power","value":"toggle"}}
  ]
}
```







### 12\.7 三键开关 templates/switch3k\.json



```JSON
{
  "description":"三键智能开关品类模板（新端点模型）：EP1 开关面板本体（3 按键），EP2~EP4 为 3 路继电器（deviceType=Relay，默认子类型 OnOffLight）。默认绑定按键 i 单击切换继电器 i。",
  "templateId":"ORV.SW.3K","category":"Switch","nameI18n":"device.switch.3key","icon":"switch3",
  "endpoints":[
    {"ep":1,"deviceType":"KeyPanel","subDeviceType":"ThreeKeyPanel","nameI18n":"device.panel",
     "caps":["Keys","KeyPress"],
     "capParams":{"Keys":{"keyCount":3,
       "keys":[{"index":0,"nameI18n":"device.key.n1"},
               {"index":1,"nameI18n":"device.key.n2"},
               {"index":2,"nameI18n":"device.key.n3"}]}}},
    {"ep":2,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n1","caps":["Power","PowerOnState"]},
    {"ep":3,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n2","caps":["Power","PowerOnState"]},
    {"ep":4,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n3","caps":["Power","PowerOnState"]}
  ],
  "defaultBinding":[
    {"trigger":"ep1.KeyPress[keyIndex=0].single","action":{"type":"local","target":"ep2.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=1].single","action":{"type":"local","target":"ep3.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=2].single","action":{"type":"local","target":"ep4.Power","value":"toggle"}}
  ]
}
```







### 12\.8 四键开关 templates/switch4k\.json



```JSON
{
  "description":"四键智能开关品类模板（新端点模型）：EP1 开关面板本体（4 按键），EP2~EP5 为 4 路继电器（deviceType=Relay，默认子类型 OnOffLight）。默认绑定按键 i 单击切换继电器 i。",
  "templateId":"ORV.SW.4K","category":"Switch","nameI18n":"device.switch.4key","icon":"switch4",
  "endpoints":[
    {"ep":1,"deviceType":"KeyPanel","subDeviceType":"FourKeyPanel","nameI18n":"device.panel",
     "caps":["Keys","KeyPress"],
     "capParams":{"Keys":{"keyCount":4,
       "keys":[{"index":0,"nameI18n":"device.key.n1"},
               {"index":1,"nameI18n":"device.key.n2"},
               {"index":2,"nameI18n":"device.key.n3"},
               {"index":3,"nameI18n":"device.key.n4"}]}}},
    {"ep":2,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n1","caps":["Power","PowerOnState"]},
    {"ep":3,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n2","caps":["Power","PowerOnState"]},
    {"ep":4,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n3","caps":["Power","PowerOnState"]},
    {"ep":5,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n4","caps":["Power","PowerOnState"]}
  ],
  "defaultBinding":[
    {"trigger":"ep1.KeyPress[keyIndex=0].single","action":{"type":"local","target":"ep2.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=1].single","action":{"type":"local","target":"ep3.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=2].single","action":{"type":"local","target":"ep4.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=3].single","action":{"type":"local","target":"ep5.Power","value":"toggle"}}
  ]
}
```



### 12\.9 六键四路开关 templates/switch6k4r\.json



```JSON
{
  "description":"六键四路智能开关品类模板（新端点模型）：EP1 开关面板本体（6 按键），EP2~EP5 为 4 路继电器（deviceType=Relay，默认子类型 OnOffLight）。默认按键 1~4 单击切换继电器 1~4；按键 5~6 默认不绑定，留作情景键。",
  "templateId":"ORV.SW.6K4R","category":"Switch","nameI18n":"device.switch.6key4relay","icon":"switch6",
  "endpoints":[
    {"ep":1,"deviceType":"KeyPanel","subDeviceType":"SixKeyPanel","nameI18n":"device.panel",
     "caps":["Keys","KeyPress"],
     "capParams":{"Keys":{"keyCount":6,
       "keys":[{"index":0,"nameI18n":"device.key.n1"},
               {"index":1,"nameI18n":"device.key.n2"},
               {"index":2,"nameI18n":"device.key.n3"},
               {"index":3,"nameI18n":"device.key.n4"},
               {"index":4,"nameI18n":"device.key.n5"},
               {"index":5,"nameI18n":"device.key.n6"}]}}},
    {"ep":2,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n1","caps":["Power","PowerOnState"]},
    {"ep":3,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n2","caps":["Power","PowerOnState"]},
    {"ep":4,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n3","caps":["Power","PowerOnState"]},
    {"ep":5,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n4","caps":["Power","PowerOnState"]}
  ],
  "defaultBinding":[
    {"trigger":"ep1.KeyPress[keyIndex=0].single","action":{"type":"local","target":"ep2.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=1].single","action":{"type":"local","target":"ep3.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=2].single","action":{"type":"local","target":"ep4.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=3].single","action":{"type":"local","target":"ep5.Power","value":"toggle"}}
  ]
}
```



### 12\.10 八键四路开关 templates/switch8k4r\.json



```JSON
{
  "description":"八键四路智能开关品类模板（新端点模型）：EP1 开关面板本体（8 按键），EP2~EP5 为 4 路继电器（deviceType=Relay，默认子类型 OnOffLight）。默认按键 1~4 单击切换继电器 1~4；按键 5~8 默认不绑定，留作情景键。",
  "templateId":"ORV.SW.8K4R","category":"Switch","nameI18n":"device.switch.8key4relay","icon":"switch8",
  "endpoints":[
    {"ep":1,"deviceType":"KeyPanel","subDeviceType":"EightKeyPanel","nameI18n":"device.panel",
     "caps":["Keys","KeyPress"],
     "capParams":{"Keys":{"keyCount":8,
       "keys":[{"index":0,"nameI18n":"device.key.n1"},
               {"index":1,"nameI18n":"device.key.n2"},
               {"index":2,"nameI18n":"device.key.n3"},
               {"index":3,"nameI18n":"device.key.n4"},
               {"index":4,"nameI18n":"device.key.n5"},
               {"index":5,"nameI18n":"device.key.n6"},
               {"index":6,"nameI18n":"device.key.n7"},
               {"index":7,"nameI18n":"device.key.n8"}]}}},
    {"ep":2,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n1","caps":["Power","PowerOnState"]},
    {"ep":3,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n2","caps":["Power","PowerOnState"]},
    {"ep":4,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n3","caps":["Power","PowerOnState"]},
    {"ep":5,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n4","caps":["Power","PowerOnState"]}
  ],
  "defaultBinding":[
    {"trigger":"ep1.KeyPress[keyIndex=0].single","action":{"type":"local","target":"ep2.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=1].single","action":{"type":"local","target":"ep3.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=2].single","action":{"type":"local","target":"ep4.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=3].single","action":{"type":"local","target":"ep5.Power","value":"toggle"}}
  ]
}
```



### 12\.11 四键三路开关 templates/switch4k3r\.json



```JSON
{
  "description":"四键三路智能开关品类模板（新端点模型）：EP1 开关面板本体（4 按键），EP2~EP4 为 3 路继电器（deviceType=Relay，默认子类型 OnOffLight）。默认按键 1~3 单击切换继电器 1~3；按键 4 默认不绑定，留作情景键。",
  "templateId":"ORV.SW.4K3R","category":"Switch","nameI18n":"device.switch.4key3relay","icon":"switch4",
  "endpoints":[
    {"ep":1,"deviceType":"KeyPanel","subDeviceType":"FourKeyPanel","nameI18n":"device.panel",
     "caps":["Keys","KeyPress"],
     "capParams":{"Keys":{"keyCount":4,
       "keys":[{"index":0,"nameI18n":"device.key.n1"},
               {"index":1,"nameI18n":"device.key.n2"},
               {"index":2,"nameI18n":"device.key.n3"},
               {"index":3,"nameI18n":"device.key.n4"}]}}},
    {"ep":2,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n1","caps":["Power","PowerOnState"]},
    {"ep":3,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n2","caps":["Power","PowerOnState"]},
    {"ep":4,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n3","caps":["Power","PowerOnState"]}
  ],
  "defaultBinding":[
    {"trigger":"ep1.KeyPress[keyIndex=0].single","action":{"type":"local","target":"ep2.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=1].single","action":{"type":"local","target":"ep3.Power","value":"toggle"}},
    {"trigger":"ep1.KeyPress[keyIndex=2].single","action":{"type":"local","target":"ep4.Power","value":"toggle"}}
  ]
}
```



### 12\.12 纯继电器开关模块（无按键） templates/switch2r\.json



```JSON
{
  "description":"入墙式纯继电器开关模块品类模板：无面板按键，EP1~EP2 为 2 路继电器（deviceType=Relay，默认子类型 OnOffLight）。适用于隐藏安装的单火/零火开关模块。",
  "templateId":"ORV.SW.2R","category":"Switch","nameI18n":"device.switch.relay2","icon":"switchModule",
  "endpoints":[
    {"ep":1,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n1","caps":["Power","PowerOnState"]},
    {"ep":2,"deviceType":"Relay","subDeviceType":"OnOffLight","nameI18n":"device.relay.n2","caps":["Power","PowerOnState"]}
  ]
}
```

### 12\.13 集成空调品类模板 templates/hvacIntegrated\.json



```JSON
{
  "description": "集成空调（暖通一体机）品类模板：单 UART 设备展开为 空调/地暖/新风/热水/主机 五个端点子设备。每个端点能力与暖通服务(serverId=246)的功能码一一对应，通过 capMappings 绑定 UART 映射实现无代码转换。空调风速 AcFanAuto+AcFanLevel 共映射到功能码 0x0C02，目标温度功能码 0x0C04 范围 5~30℃。",
  "templateId": "ORV.HVAC.INTEGRATED",
  "category": "HVAC",
  "nameI18n": "device.hvac.integrated",
  "icon": "hvac",
  "protocol": "uart",
  "endpoints": [
    {
      "ep": 1,
      "deviceType": "AirConditioner",
      "subDeviceType": "AirConditioner",
      "nameI18n": "device.hvac.ac",
      "caps": [
        "Power",
        "AirConMode",
        "TargetTemp",
        "AcFanAuto",
        "AcFanLevel",
        "SwingUpDown",
        "SwingLeftRight",
        "Anion",
        "FanCoilCleanTime",
        "CurrentTemp",
        "Humidity"
      ]
    },
    {
      "ep": 2,
      "deviceType": "FloorHeating",
      "subDeviceType": "FloorHeating",
      "nameI18n": "device.hvac.fh",
      "caps": [
        "Power",
        "TargetTemp",
        "CurrentTemp",
        "Humidity"
      ]
    },
    {
      "ep": 3,
      "deviceType": "FreshAir",
      "subDeviceType": "FreshAir",
      "nameI18n": "device.hvac.fa",
      "caps": [
        "Power",
        "FreshAirVolume",
        "FilterReset"
      ]
    },
    {
      "ep": 4,
      "deviceType": "WaterHeater",
      "subDeviceType": "WaterHeater",
      "nameI18n": "device.hvac.wh",
      "caps": [
        "Power",
        "ZeroColdWater",
        "ZeroColdWaterDuration",
        "ZeroColdWaterJog"
      ]
    },
    {
      "ep": 5,
      "deviceType": "HvacHost",
      "subDeviceType": "HvacHost",
      "nameI18n": "device.hvac.host",
      "caps": [
        "CompressorFreq",
        "FaultAlarm",
        "EnergyStat",
        "HostRunMode",
        "OutdoorTemp"
      ]
    }
  ],
  "capMappings": {
    "ep1.Power": "MAP.Power.UART.AC",
    "ep1.AirConMode": "MAP.AirConMode.UART",
    "ep1.TargetTemp": "MAP.TargetTemp.UART.AC",
    "ep1.AcFanAuto": "MAP.AcFan.UART",
    "ep1.AcFanLevel": "MAP.AcFan.UART",
    "ep1.SwingUpDown": "MAP.SwingUpDown.UART",
    "ep1.SwingLeftRight": "MAP.SwingLeftRight.UART",
    "ep1.Anion": "MAP.Anion.UART",
    "ep1.FanCoilCleanTime": "MAP.FanCoilCleanTime.UART",
    "ep1.CurrentTemp": "MAP.CurrentTemp.UART",
    "ep1.Humidity": "MAP.Humidity.UART",
    "ep2.Power": "MAP.Power.UART.FH",
    "ep2.TargetTemp": "MAP.TargetTemp.UART.FH",
    "ep2.CurrentTemp": "MAP.CurrentTemp.UART",
    "ep2.Humidity": "MAP.Humidity.UART",
    "ep3.Power": "MAP.Power.UART.FA",
    "ep3.FreshAirVolume": "MAP.FreshAirVolume.UART",
    "ep3.FilterReset": "MAP.FilterReset.UART",
    "ep4.Power": "MAP.Power.UART.WH",
    "ep4.ZeroColdWater": "MAP.ZeroColdWater.UART",
    "ep4.ZeroColdWaterDuration": "MAP.ZeroColdWaterDuration.UART",
    "ep4.ZeroColdWaterJog": "MAP.ZeroColdWaterJog.UART",
    "ep5.CompressorFreq": "MAP.CompressorFreq.UART",
    "ep5.FaultAlarm": "MAP.FaultAlarm.UART",
    "ep5.EnergyStat": "MAP.EnergyStat.UART",
    "ep5.HostRunMode": "MAP.HostRunMode.UART",
    "ep5.OutdoorTemp": "MAP.OutdoorTemp.UART"
  }
}
```

### 12\.14 管状电机 templates/curtainTubular\.json

```JSON
{
  "description": "管状电机品类模板（ZigBee Window Covering）：可设卷帘/百叶帘/斑马帘/香格里拉帘四种帘类，叶片角度随帘类、限位设置、微调、电机转向。",
  "templateId": "ORV.CURTAIN.TUBULAR",
  "category": "Curtain",
  "nameI18n": "device.curtain.tubular",
  "icon": "curtainTubular",
  "endpoints": [
    {
      "ep": 1,
      "deviceType": "Curtain",
      "subDeviceType": "TubularMotor",
      "caps": [
        "CurtainAction",
        "CurtainPosition",
        "CurtainAngle",
        "CurtainReverse",
        "CurtainType",
        "CurtainLimitSet",
        "CurtainMicroAdjust"
      ]
    }
  ]
}
```

### 12\.15 梦幻帘 templates/curtainSheer\.json

```JSON
{
  "description": "梦幻帘/光影帘品类模板（ZigBee Window Covering）：开/关/停 + 百分比行程 + 叶片角度（0~170°）+ 电机转向。",
  "templateId": "ORV.CURTAIN.SHEER",
  "category": "Curtain",
  "nameI18n": "device.curtain.sheer",
  "icon": "curtainSheer",
  "endpoints": [
    {
      "ep": 1,
      "deviceType": "Curtain",
      "subDeviceType": "DreamCurtain",
      "caps": [
        "CurtainAction",
        "CurtainPosition",
        "CurtainAngle",
        "CurtainReverse"
      ]
    }
  ]
}
```

### 12\.16 开合帘 templates/curtainMotor\.json

```JSON
{
  "description": "开合帘电机品类模板（ZigBee Window Covering）：开/关/停 + 百分比行程 + 电机转向；FindDevice 构建期注入。",
  "templateId": "ORV.CURTAIN.MOTOR",
  "category": "Curtain",
  "nameI18n": "device.curtain.motor",
  "icon": "curtainMotor",
  "endpoints": [
    {
      "ep": 1,
      "deviceType": "Curtain",
      "subDeviceType": "CurtainMotor",
      "caps": [
        "CurtainAction",
        "CurtainPosition",
        "CurtainReverse"
      ]
    }
  ]
}
```

### 12\.17 其他品类模板



```JSON
{"description":"风扇品类模板","templateId":"ORV.FAN","category":"Fan","nameI18n":"device.fan","icon":"fan",
 "endpoints":[{"ep":1,"type":"Fan","subCategory":"Fan","caps":["Power","FanSpeed","FanMode","FanOscillate","FanTimer"]}]}
```

```JSON
{"description":"对开窗帘品类模板","templateId":"ORV.CURTAIN.DOUBLE","category":"Curtain","nameI18n":"device.curtain.double","icon":"curtainDouble",
 "endpoints":[{"ep":1,"type":"Curtain","subCategory":"Curtain","caps":["CurtainPosition","CurtainAction","CurtainReverse"]}]}
```

```JSON
{"description":"卷帘品类模板","templateId":"ORV.CURTAIN.ROLLER","category":"Curtain","nameI18n":"device.curtain.roller","icon":"curtainRoller",
 "endpoints":[{"ep":1,"type":"Curtain","subCategory":"Curtain","caps":["CurtainPosition","CurtainAction","CurtainReverse"]}]}
```

```JSON
{"description":"百叶窗品类模板","templateId":"ORV.CURTAIN.VENETIAN","category":"Curtain","nameI18n":"device.curtain.venetian","icon":"curtainVenetian",
 "endpoints":[{"ep":1,"type":"Curtain","subCategory":"Curtain","caps":["CurtainPosition","CurtainAction","CurtainAngle","CurtainReverse"]}]}
```

```JSON
{"description":"空调品类模板","templateId":"ORV.AIRCON","category":"AirConditioner","nameI18n":"device.aircon","icon":"aircon",
 "endpoints":[{"ep":1,"type":"AirCon","subCategory":"AirCon",
   "caps":["Power","AirConMode","TargetTemp","CurrentTemp","AirConFanSpeed","SwingMode","EcoMode","ChildLock"]}]}
```

```JSON
{"description":"地暖控制器品类模板","templateId":"ORV.HEATING","category":"FloorHeating","nameI18n":"device.heating","icon":"heating",
 "endpoints":[{"ep":1,"type":"Heating","subCategory":"Heating",
   "caps":["Power","TargetTemp","CurrentTemp","HeatingMode","HeatingWaterTemp","ChildLock"]}]}
```

```JSON
{"description":"热水器品类模板","templateId":"ORV.WATERHEATER","category":"WaterHeater","nameI18n":"device.waterheater","icon":"waterheater",
 "endpoints":[{"ep":1,"type":"WaterHeater","subCategory":"WaterHeater",
   "caps":["Power","WaterTemp","WaterMode","WaterRemain","ChildLock"]}]}
```

```JSON
{"description":"新风系统品类模板","templateId":"ORV.FRESHAIR","category":"FreshAir","nameI18n":"device.freshair","icon":"freshair",
 "endpoints":[{"ep":1,"type":"FreshAir","subCategory":"FreshAir",
   "caps":["Power","FreshAirMode","FreshAirSpeed","FilterLife","PM25","CO2","HeatExchange","Temperature"]}]}
```

```JSON
{"description":"PIR 运动传感器品类模板","templateId":"ORV.SENSOR.PIR","category":"Sensor","nameI18n":"device.sensor.pir","icon":"sensorPir","power":"battery",
 "endpoints":[{"ep":1,"type":"Sensor","subCategory":"Sensor","caps":["Motion","Illuminance","BatteryLevel","LowBattery"]}]}
```

```JSON
{"description":"毫米波人体存在传感器品类模板","templateId":"ORV.SENSOR.PRESENCE","category":"Sensor","nameI18n":"device.sensor.presence","icon":"sensorPresence","power":"wired",
 "endpoints":[{"ep":1,"type":"Sensor","subCategory":"Sensor","caps":["Presence","PresenceDistance","PresenceSensitivity","Illuminance"]}]}
```

```JSON
{"description":"门窗磁传感器品类模板","templateId":"ORV.SENSOR.CONTACT","category":"Sensor","nameI18n":"device.sensor.contact","icon":"sensorContact","power":"battery",
 "endpoints":[{"ep":1,"type":"Sensor","subCategory":"Sensor","caps":["ContactState","TamperAlarm","BatteryLevel","LowBattery"]}]}
```

```JSON
{"description":"温湿度传感器品类模板","templateId":"ORV.SENSOR.THP","category":"Sensor","nameI18n":"device.sensor.thp","icon":"sensorThp","power":"battery",
 "endpoints":[{"ep":1,"type":"Sensor","subCategory":"Sensor","caps":["Temperature","Humidity","BatteryLevel","LowBattery"]}]}
```

```JSON
{"description":"一键 SOS 紧急按钮品类模板","templateId":"ORV.SOS","category":"Alarm","nameI18n":"device.sos","icon":"sos","power":"battery",
 "endpoints":[{"ep":1,"type":"Alarm","subCategory":"Alarm","caps":["SosAlarm","BatteryLevel","LowBattery"]}]}
```

```JSON
{"description":"烟雾报警器品类模板","templateId":"ORV.SMOKE","category":"Alarm","nameI18n":"device.smoke","icon":"smoke","power":"battery",
 "endpoints":[{"ep":1,"type":"Alarm","subCategory":"Alarm","caps":["SmokeAlarm","SmokeDensity","SelfTest","BatteryLevel","LowBattery","FaultAlarm"]}]}
```



### 12\.18 单个设备字段定义

单个设备结构体仅保留设备实例识别、归属、协议定位、类型和空间归属所需的最低字段。设备结构中的原 `type` 统一改为 `deviceType`，原 `subCategory` 统一改为 `subDeviceType`；能力定义中的 `type` 仍表示能力类型。

|字段|类型|必填|定义|
|---|---|---|---|
|`deviceId`|string|是|设备实例唯一 ID。APP、桌面、语音、云端控制均使用 `deviceId + pid` 定位设备能力。|
|`parentId`|string|是|父设备 ID。子设备场景下等于所属网关或父级设备的 `deviceId`。|
|`mac`|string|是|物理设备 MAC / IEEE 地址，用于网关和底层协议定位。|
|`profileId`|string|是|设备型号 Profile ID，用于绑定模板、默认值和能力映射。|
|`modelId`|string|是|设备型号识别 ID，通常来自 ZigBee Basic 信息或其他协议识别结果。|
|`manufacturer`|string|是|厂商标识，如 `ORVIBO`。|
|`protocol`|enum|是|接入协议，如 `zigbee`、`uart`、`matter`。|
|`endpoint`|number|是|协议端点。网关内部用于建立端点映射，上层业务不直接使用。|
|`deviceType`|string|是|设备大类，统一替代设备结构中的原 `type` 字段。|
|`subDeviceType`|string|是|设备子类型，统一替代设备结构中的原 `subCategory` 字段。|
|`deviceName`|string|是|设备展示名称。可来自云端、用户命名或默认名称。|
|`roomId`|string|是|设备所属房间 ID。|

### 12\.19 设备类型与设备子类型定义

`deviceType` 表示设备大类，`subDeviceType` 表示设备子类型。二者共同决定设备默认展示、交互形态和模板能力组合。

|`deviceType`|`subDeviceType`|定义|
|---|---|---|
|MixPad|MixPad|网关本体。|
|`Light`|`OnOffLight`|普通开关灯。|
|`Light`|`DimmableLight`|调光灯。|
|`Light`|`CctLight`|色温灯。|
|`Light`|`RgbwLight`|全彩灯。|
|`Relay`|`OnOffLight`|开关继电器回路，默认绑定开关型灯，按普通开关灯控制和展示。|
|`Relay`|`Fan`|开关继电器回路，用户绑定风扇类开关量负载时使用，按风扇控制和展示。|
|`KeyPanel`|`OneKeyPanel`|一键开关|
|`KeyPanel`|`TwoKeyPanel`|两键开关|
|`KeyPanel`|`ThreeKeyPanel`|三键开关|
|`KeyPanel`|`FourKeyPanel`|四键开关|
|`KeyPanel`|`SixKeyPanel`|六键面板本体。|
|`KeyPanel`|`EightKeyPanel`|八键面板本体。|
|`Fan`|`Fan`|风扇。|
|`Curtain`|`CurtainMotor`|开合帘电机（动力款/精筑/超静音）。|
|`Curtain`|`TubularMotor`|管状电机，可设卷帘/百叶帘/斑马帘/香格里拉帘。|
|`Curtain`|`DreamCurtain`|梦幻帘 / 3D 光影帘。|
|`Curtain`|`VenetianBlind`|百叶帘/调光帘。|
|`AirConditioner`|`AirConditioner`|空调（含暖通集成机空调端点）。|
|`FloorHeating`|`FloorHeating`|地暖（含暖通集成机地暖端点）。|
|`WaterHeater`|`WaterHeater`|热水器（含暖通集成机热水端点）。|
|`FreshAir`|`FreshAir`|新风（含暖通集成机新风端点）。|
|`HvacHost`|`HvacHost`|暖通集成机主机端点：承载主机模式、室外温度、累计能耗、故障等主机级能力。|
|`Sensor`|`MotionSensor`|移动传感器。|
|`Sensor`|`PresenceSensor`|人体存在传感器。|
|`Sensor`|`ContactSensor`|门磁。|
|`Sensor`|`TemperatureHumiditySensor`|温湿度传感器。<br>|
|`SecuritySensor`|`SosButton`|SOS 按钮。|
|`SecuritySensor`|`SmokeDetector`|烟雾报警器。|



---



## Profile 与 Mapping 绑定示例



Profile 中通过 `capMappings` 为每个 pid 指定 mappingId。云端下发 deviceCreate 时，该字段被原样带入。



```JSON
{
  "profileId": "ORV.LIGHT.CCT.M872BB12D20AF472F865105C5F4DC9223",
  "basedOn": "ORV.LIGHT.CCT",
  "capMappings": {
    "Power": "MAP.Power.ZB.Std",
    "Brightness": "MAP.Brightness.ZB.Std",
    "ColorTemp": "MAP.ColorTemp.ZB.Std",
    "PowerOnState": "MAP.PowerOnState.ZB.Std",
    "TransitionOnTime": "MAP.TransitionOnTime.ZB.Std",
    "TransitionOffTime": "MAP.TransitionOffTime.ZB.Std"
  }
}
```



---



## 设备实例化Profile文件

### 14款色温灯 / 调光灯 Profile 实例化



\> \*\***统一默认值约定**\*\*：

> - `Power.default = true`
> 
> - `Brightness.default = 70%`
> 
> - `ColorTemp.default = 色温上限`
> 
> - `PowerOnState.default = "keep"`
> 
> - `TransitionOnTime.default = 2000`
> 
> - `TransitionOffTime.default = 2000`
> 
> 



#### 银河智能柔光射灯

```JSON
{
  "description":"欧瑞博『银河智能柔光射灯』色温灯：ZigBee，色温 2700K~6000K，默认开/亮度 70%/色温 6000K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.M00000008E5","basedOn":"ORV.LIGHT.CCT",
  "model":"00000008e5","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.galaxySpot",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6000}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6000,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 银河智能柔光筒灯

```JSON
{
  "description":"欧瑞博『银河智能柔光筒灯』色温灯：ZigBee，色温 2700K~6000K，默认开/亮度 70%/色温 6000K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.M00000008E6","basedOn":"ORV.LIGHT.CCT",
  "model":"00000008e6","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.galaxyDownlight",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6000}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6000,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 苍穹 lite 吸顶灯

```JSON
{
  "description":"欧瑞博『苍穹 lite 吸顶灯』色温灯：ZigBee，色温 2700K~6500K，默认开/亮度 70%/色温 6500K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.M872BB12D20AF472F865105C5F4DC9223","basedOn":"ORV.LIGHT.CCT",
  "model":"872bb12d20af472f865105c5f4dc9223","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.cangqiongLite",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6500}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6500,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 防眩智能射灯 S3

```JSON
{
  "description":"欧瑞博『防眩智能射灯 S3』色温灯：ZigBee，色温 2700K~6000K，默认开/亮度 70%/色温 6000K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.M0C33CBCD224345E2AEDE09ED62E40B24","basedOn":"ORV.LIGHT.CCT",
  "model":"0c33cbcd224345e2aede09ed62e40b24","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.antiglareS3",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6000}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6000,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 智能灯带控制器二代

```JSON
{
  "description":"欧瑞博『智能灯带控制器二代』色温灯带控制器：ZigBee，色温 2700K~6500K，默认开/亮度 70%/色温 6500K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.MF731C19A484C419282051494CEECD66A","basedOn":"ORV.LIGHT.CCT",
  "model":"f731c19a484c419282051494ceecd66a","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.stripCtrlV2",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6500}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6500,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 智能磁吸射灯（S 系列）

```JSON
{
  "description":"欧瑞博『智能磁吸射灯（S 系列）』色温灯：ZigBee，色温 2700K~6000K，默认开/亮度 70%/色温 6000K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.M13DA53959FCA4BC881242A39733EA7CC","basedOn":"ORV.LIGHT.CCT",
  "model":"13da53959fca4bc881242a39733ea7cc","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.magneticS",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6000}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6000,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 防眩智能射灯 S5

```JSON
{
  "description":"欧瑞博『防眩智能射灯 S5』色温灯：ZigBee，色温 2700K~6000K，默认开/亮度 70%/色温 6000K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.MF4CB9031811D437A8E7B102F010F1E3E","basedOn":"ORV.LIGHT.CCT",
  "model":"f4cb9031811d437a8e7b102f010f1e3e","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.antiglareS5",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6000}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6000,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 超薄智能筒灯 S3

```JSON
{
  "description":"欧瑞博『超薄智能筒灯 S3』色温灯：ZigBee，色温 2700K~6000K，默认开/亮度 70%/色温 6000K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.M0043F910A7374DB48B27C25EE5FF77B9","basedOn":"ORV.LIGHT.CCT",
  "model":"0043f910a7374db48b27c25ee5ff77b9","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.slimDownlightS3",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6000}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6000,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### S0 智能射灯

```JSON
{
  "description":"欧瑞博『S0 智能射灯』色温灯：ZigBee，色温 2700K~6000K，默认开/亮度 70%/色温 6000K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.M294339FDC9B04613BB6CF1569305B78C","basedOn":"ORV.LIGHT.CCT",
  "model":"294339fdc9b04613bb6cf1569305b78c","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.s0Spot",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6000}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6000,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### S0 智能筒灯

```JSON
{
  "description":"欧瑞博『S0 智能筒灯』色温灯：ZigBee，色温 2700K~6000K，默认开/亮度 70%/色温 6000K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.M71B94D0309094D1E9C678E4C21BBF878","basedOn":"ORV.LIGHT.CCT",
  "model":"71b94d0309094d1e9c678e4c21bbf878","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.s0Downlight",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6000}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6000,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 智能调光模块（无色温）

```JSON
{
  "description":"欧瑞博『智能调光模块』调光灯：ZigBee，仅支持开关与亮度调节，无色温能力。默认开/亮度 70%，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.DIM.MCB7CE9FE2CB147E69C5EA700B39B3D5B","basedOn":"ORV.LIGHT.DIM",
  "model":"cb7ce9fe2cb147e69c5ea700b39b3d5b","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.dimModule",
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 防眩智能射灯 柔光系列（无色温）

```JSON
{
  "description":"欧瑞博『防眩智能射灯 柔光系列』调光灯：ZigBee，无色温能力。默认开/亮度 70%，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.DIM.M1A20628504BF48C88ED698FE96B7867C","basedOn":"ORV.LIGHT.DIM",
  "model":"1a20628504bf48c88ed698fe96b7867c","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.antiglareSoftSpot",
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 防眩智能筒灯 柔光系列（无色温）

```JSON
{
  "description":"欧瑞博『防眩智能筒灯 柔光系列』调光灯：ZigBee，无色温能力。默认开/亮度 70%，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.DIM.M5C6F32D7DA624E2AB1E328D5894E176D","basedOn":"ORV.LIGHT.DIM",
  "model":"5c6f32d7da624e2ab1e328d5894e176d","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.antiglareSoftDownlight",
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



#### 智能格栅灯 S10

```JSON
{
  "description":"欧瑞博『智能格栅灯 S10』色温灯：ZigBee，色温 2700K~6000K，默认开/亮度 70%/色温 6000K，缓亮/缓灭 2s。",
  "profileId":"ORV.LIGHT.CCT.MA4BD2E25D87B4ACA975D6E8101C03DBF","basedOn":"ORV.LIGHT.CCT",
  "model":"a4bd2e25d87b4aca975d6e8101c03dbf","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.light.grilleS10",
  "overrides":{"ep1.ColorTemp.range":{"min":2700,"max":6000}},
  "defaults":{"ep1.Power":true,"ep1.Brightness":70,"ep1.ColorTemp":6000,
              "ep1.PowerOnState":"keep","ep1.TransitionOnTime":2000,"ep1.TransitionOffTime":2000}
}
```



---

### 24款开关型号 Profile 实例化（《开关型号》表全量 24 款）



统一约定：



- 所有 Profile 的 defaults 中继电器 `Power: false`、`PowerOnState: "keep"`；

- capMappings 从模板继承（全部命中 MappingPool 中 ZigBee 标准默认实现，Profile 不再显式声明）；

- 端点布局由 basedOn 模板决定：EP1 面板（无面板型号除外），EP2 起为继电器；

- 系统能力 `FindDevice` / `Online` 构建期自动注入。

#### 型号总表



|\#|profileId|basedOn|modelId|按键|继电器|名称|
|---|---|---|---|---|---|---|
|1|ORV\.SW\.C1\.1K|ORV\.SW\.1K|bb9f06044ad04f43aaeb9e6149e266a5|1|1|经典系列智能开关C1（一开）|
|2|ORV\.SW\.C1\.2K|ORV\.SW\.2K|009ca2d0eaf64c868cedfd9039a5a196|2|2|经典系列智能开关C1（二开）|
|3|ORV\.SW\.C1\.3K|ORV\.SW\.3K|cd2615bafa7d405585f816365c23bbd2|3|3|经典系列智能开关C1（三开）|
|4|ORV\.SW\.GAUSS\.1K|ORV\.SW\.1K|0c66001271c64df288302ba7b6821445|1|1|高斯智能开关（一开）（飞比3\.0）|
|5|ORV\.SW\.GAUSS\.2K|ORV\.SW\.2K|ce6a00a00e1b43a8aa86b1ad41a7756a|2|2|高斯智能开关（二开）（飞比3\.0）|
|6|ORV\.SW\.GAUSS\.3K|ORV\.SW\.3K|905b6bd1a1084147a4747aac37ed0677|3|3|高斯智能开关（三开）（飞比3\.0）|
|7|ORV\.SW\.GAUSS\.4K|ORV\.SW\.6K4R|b46325fe44e44700bf8ec33fb9321d82|6|4|高斯智能开关（四开）（泰凌微芯片）|
|8|ORV\.SW\.MIX\.FB\.1K|ORV\.SW\.1K|b7313321dbe74da384d136a2a3fa2005|1|1|MixSwitch 智能开关（一开）（飞比3\.0）|
|9|ORV\.SW\.MIX\.FB\.2K|ORV\.SW\.2K|f0577b42058845d1941391d3f04f871a|2|2|MixSwitch 智能开关（二开）（飞比3\.0）|
|10|ORV\.SW\.MIX\.FB\.3K|ORV\.SW\.3K|f58591161f344ccea242688a6de7d25d|3|3|MixSwitch 智能开关（三开）（飞比3\.0）|
|11|ORV\.SW\.MIX\.TL\.4K|ORV\.SW\.6K4R|c2ea8c76f9fe40e5a7de5e8fb8dfb765|6|4|MixSwitch 智能开关（四开）（泰凌微芯片）|
|12|ORV\.SW\.MIX\.TL\.1K|ORV\.SW\.1K|9ca229b547c64a53955da744243af0be|1|1|MixSwitch 智能开关（一开）（泰凌微芯片）|
|13|ORV\.SW\.MIX\.TL\.2K|ORV\.SW\.2K|00f6229adae24939afe5f73696af8343|2|2|MixSwitch 智能开关（二开）（泰凌微芯片）|
|14|ORV\.SW\.MIX\.TL\.3K|ORV\.SW\.3K|3cf4b48740314221971b12c03cce2f3d|3|3|MixSwitch 智能开关（三开）（泰凌微芯片）|
|15|ORV\.SW\.TP\.1K|ORV\.SW\.1K|68cd193365744ec6a0b2d6aa474f9e42|1|1|Touch Pro 智能开关（一开）|
|16|ORV\.SW\.TP\.2K|ORV\.SW\.2K|a25b2cdd8c7347d0b450e86815ecaaef|2|2|Touch Pro 智能开关（二开）|
|17|ORV\.SW\.TP\.3K|ORV\.SW\.3K|9ec2cfbbc04c479e99a6b683946f023c|3|3|Touch Pro 智能开关（三开）|
|18|ORV\.SW\.BACH\.4K|ORV\.SW\.4K|0000000865|4|4|MixSwitch · Bach 智能开关（四键）（降本版）|
|19|ORV\.SW\.BACH\.8K|ORV\.SW\.8K4R|0000000866|8|4|MixSwitch · Bach 智能开关（八键）（降本版）|
|20|ORV\.SW\.S1\.2K|ORV\.SW\.2K|0000000900|2|2|银河智能开关 S1（二键）|
|21|ORV\.SW\.S1\.4K|ORV\.SW\.4K|00000008fd|4|4|银河智能开关 S1（四键）|
|22|ORV\.SW\.S1\.8K|ORV\.SW\.8K4R|00000008ff|8|4|银河智能开关 S1（八键）|
|23|ORV\.SW\.INWALL\.SF\.2R|ORV\.SW\.2R|2810c2403b9c4a5db62cc62d1030d95e|0|2|智能开关（入墙式）单火版|
|24|ORV\.SW\.HIDDEN\.NW\.4K3R|ORV\.SW\.4K3R|bbfed49c738948b989911f9f9f73d759|4|3|隐藏式零火线开关（国标版）|







#### 经典系列 C1



```JSON
{
  "description":"欧瑞博『经典系列智能开关C1（一开）』：ZigBee，EP1 面板（1 按键）+ EP2 继电器 1 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.C1.1K","basedOn":"ORV.SW.1K",
  "model":"bb9f06044ad04f43aaeb9e6149e266a5","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.c1.1key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『经典系列智能开关C1（二开）』：ZigBee，EP1 面板（2 按键）+ EP2~EP3 继电器 2 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.C1.2K","basedOn":"ORV.SW.2K",
  "model":"009ca2d0eaf64c868cedfd9039a5a196","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.c1.2key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『经典系列智能开关C1（三开）』：ZigBee，EP1 面板（3 按键）+ EP2~EP4 继电器 3 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.C1.3K","basedOn":"ORV.SW.3K",
  "model":"cd2615bafa7d405585f816365c23bbd2","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.c1.3key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep"}
}
```



#### 高斯系列



```JSON
{
  "description":"欧瑞博『高斯智能开关（一开）』（飞比3.0）：ZigBee，EP1 面板（1 按键）+ EP2 继电器 1 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.GAUSS.1K","basedOn":"ORV.SW.1K",
  "model":"0c66001271c64df288302ba7b6821445","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.gauss.1key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『高斯智能开关（二开）』（飞比3.0）：ZigBee，EP1 面板（2 按键）+ EP2~EP3 继电器 2 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.GAUSS.2K","basedOn":"ORV.SW.2K",
  "model":"ce6a00a00e1b43a8aa86b1ad41a7756a","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.gauss.2key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『高斯智能开关（三开）』（飞比3.0）：ZigBee，EP1 面板（3 按键）+ EP2~EP4 继电器 3 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.GAUSS.3K","basedOn":"ORV.SW.3K",
  "model":"905b6bd1a1084147a4747aac37ed0677","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.gauss.3key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『高斯智能开关（四开）』（泰凌微芯片）：ZigBee，EP1 面板（6 按键）+ EP2~EP5 继电器 4 路；按键 5~6 为情景键，默认不绑定继电器。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.GAUSS.4K","basedOn":"ORV.SW.6K4R",
  "model":"b46325fe44e44700bf8ec33fb9321d82","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.gauss.4key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep",
              "ep5.Power":false,"ep5.PowerOnState":"keep"}
}
```



#### MixSwitch（飞比芯片，3\.0 版本）



```JSON
{
  "description":"欧瑞博『MixSwitch 智能开关（一开）』（飞比3.0）：ZigBee，EP1 面板（1 按键）+ EP2 继电器 1 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.MIX.FB.1K","basedOn":"ORV.SW.1K",
  "model":"b7313321dbe74da384d136a2a3fa2005","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.mixFb.1key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『MixSwitch 智能开关（二开）』（飞比3.0）：ZigBee，EP1 面板（2 按键）+ EP2~EP3 继电器 2 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.MIX.FB.2K","basedOn":"ORV.SW.2K",
  "model":"f0577b42058845d1941391d3f04f871a","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.mixFb.2key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『MixSwitch 智能开关（三开）』（飞比3.0）：ZigBee，EP1 面板（3 按键）+ EP2~EP4 继电器 3 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.MIX.FB.3K","basedOn":"ORV.SW.3K",
  "model":"f58591161f344ccea242688a6de7d25d","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.mixFb.3key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep"}
}
```



#### MixSwitch（泰凌微芯片）



```JSON
{
  "description":"欧瑞博『MixSwitch 智能开关（一开）』（泰凌微芯片）：ZigBee，EP1 面板（1 按键）+ EP2 继电器 1 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.MIX.TL.1K","basedOn":"ORV.SW.1K",
  "model":"9ca229b547c64a53955da744243af0be","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.mixTl.1key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『MixSwitch 智能开关（二开）』（泰凌微芯片）：ZigBee，EP1 面板（2 按键）+ EP2~EP3 继电器 2 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.MIX.TL.2K","basedOn":"ORV.SW.2K",
  "model":"00f6229adae24939afe5f73696af8343","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.mixTl.2key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『MixSwitch 智能开关（三开）』（泰凌微芯片）：ZigBee，EP1 面板（3 按键）+ EP2~EP4 继电器 3 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.MIX.TL.3K","basedOn":"ORV.SW.3K",
  "model":"3cf4b48740314221971b12c03cce2f3d","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.mixTl.3key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『MixSwitch 智能开关（四开）』（泰凌微芯片）：ZigBee，EP1 面板（6 按键）+ EP2~EP5 继电器 4 路；按键 5~6 为情景键，默认不绑定继电器。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.MIX.TL.4K","basedOn":"ORV.SW.6K4R",
  "model":"c2ea8c76f9fe40e5a7de5e8fb8dfb765","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.mixTl.4key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep",
              "ep5.Power":false,"ep5.PowerOnState":"keep"}
}
```



#### Touch Pro 系列



```JSON
{
  "description":"欧瑞博『Touch Pro 智能开关（一开）』：ZigBee，EP1 面板（1 按键）+ EP2 继电器 1 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.TP.1K","basedOn":"ORV.SW.1K",
  "model":"68cd193365744ec6a0b2d6aa474f9e42","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.tp.1key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『Touch Pro 智能开关（二开）』：ZigBee，EP1 面板（2 按键）+ EP2~EP3 继电器 2 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.TP.2K","basedOn":"ORV.SW.2K",
  "model":"a25b2cdd8c7347d0b450e86815ecaaef","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.tp.2key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『Touch Pro 智能开关（三开）』：ZigBee，EP1 面板（3 按键）+ EP2~EP4 继电器 3 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.TP.3K","basedOn":"ORV.SW.3K",
  "model":"9ec2cfbbc04c479e99a6b683946f023c","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.tp.3key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep"}
}
```



#### MixSwitch · Bach（降本版）



```JSON
{
  "description":"欧瑞博『MixSwitch · Bach 智能开关（四键）』（降本版）：ZigBee，EP1 面板（4 按键）+ EP2~EP5 继电器 4 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.BACH.4K","basedOn":"ORV.SW.4K",
  "model":"0000000865","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.bach.4key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep",
              "ep5.Power":false,"ep5.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『MixSwitch · Bach 智能开关（八键）』（降本版）：ZigBee，EP1 面板（8 按键）+ EP2~EP5 继电器 4 路；按键 5~8 为情景键，默认不绑定继电器。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.BACH.8K","basedOn":"ORV.SW.8K4R",
  "model":"0000000866","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.bach.8key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep",
              "ep5.Power":false,"ep5.PowerOnState":"keep"}
}
```



#### 银河 S1 系列



```JSON
{
  "description":"欧瑞博『银河智能开关 S1（二键）』：ZigBee，EP1 面板（2 按键）+ EP2~EP3 继电器 2 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.S1.2K","basedOn":"ORV.SW.2K",
  "model":"0000000900","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.s1.2key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『银河智能开关 S1（四键）』：ZigBee，EP1 面板（4 按键）+ EP2~EP5 继电器 4 路。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.S1.4K","basedOn":"ORV.SW.4K",
  "model":"00000008fd","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.s1.4key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep",
              "ep5.Power":false,"ep5.PowerOnState":"keep"}
}
```



```JSON
{
  "description":"欧瑞博『银河智能开关 S1（八键）』：ZigBee，EP1 面板（8 按键）+ EP2~EP5 继电器 4 路；按键 5~8 为情景键，默认不绑定继电器。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.S1.8K","basedOn":"ORV.SW.8K4R",
  "model":"00000008ff","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.s1.8key",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep",
              "ep5.Power":false,"ep5.PowerOnState":"keep"}
}
```



#### 智能开关（入墙式）单火版



```JSON
{
  "description":"欧瑞博『智能开关（入墙式）单火版』：ZigBee，无面板按键，EP1~EP2 为 2 路继电器（deviceType=Relay，默认子类型 OnOffLight）。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.INWALL.SF.2R","basedOn":"ORV.SW.2R",
  "model":"2810c2403b9c4a5db62cc62d1030d95e","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.inwallSf",
  "defaults":{"ep1.Power":false,"ep1.PowerOnState":"keep",
              "ep2.Power":false,"ep2.PowerOnState":"keep"}
}
```



#### 隐藏式零火线开关（国标版）



```JSON
{
  "description":"欧瑞博『隐藏式零火线开关（国标版）』：ZigBee，EP1 面板（4 按键）+ EP2~EP4 继电器 3 路；按键 4 为情景键，默认不绑定继电器。继电器默认关 / 断电记忆 keep。",
  "profileId":"ORV.SW.HIDDEN.NW.4K3R","basedOn":"ORV.SW.4K3R",
  "model":"bbfed49c738948b989911f9f9f73d759","manufacturer":"ORVIBO","protocol":"zigbee",
  "nameI18n":"device.switch.hiddenNw",
  "defaults":{"ep2.Power":false,"ep2.PowerOnState":"keep",
              "ep3.Power":false,"ep3.PowerOnState":"keep",
              "ep4.Power":false,"ep4.PowerOnState":"keep"}
}
```



### 2款集成空调 Profile 实例化

#### 欧瑞博集成空调S350L

```JSON
{
  "description": "欧瑞博『集成空调 S350L』暖通一体机 Profile：UART(serverId=246) 接入，五端点；能力与功能码 1:1 对应。含能耗统计。",
  "profileId": "ORV.HVAC.S350L",
  "basedOn": "ORV.HVAC.INTEGRATED",
  "modelId": "200000088B",
  "manufacturer": "ORVIBO",
  "protocol": "uart",
  "nameI18n": "device.hvac.s350l",
  "overrides": {
    "ep1.AirConMode.values": [
      "cool",
      "heat",
      "fan",
      "dry",
      "quickHeat"
    ],
    "ep1.TargetTemp.range": {
      "min": 10,
      "max": 32
    },
    "ep1.TargetTemp.rangeByMode": {
      "dependsOn": "AirConMode",
      "ranges": {
        "cool": {
          "min": 16,
          "max": 32
        },
        "heat": {
          "min": 10,
          "max": 30
        },
        "quickHeat": {
          "min": 10,
          "max": 30
        }
      },
      "appliesWhen": [
        "cool",
        "heat",
        "quickHeat"
      ],
      "comment": "以产品手册为准：制冷 16~32℃、制热 10~30℃；功能码表 0x0C04 标注的 5~30℃ 为协议级范围，制冷上限按产品取 32℃。送风/除湿模式不支持温度设置。"
    },
    "ep2.TargetTemp.range": {
      "min": 10,
      "max": 30
    }
  },
  "defaults": {
    "ep1.Power": false,
    "ep1.AirConMode": "cool",
    "ep1.TargetTemp": 26,
    "ep1.AcFanAuto": true,
    "ep1.AcFanLevel": 50,
    "ep1.SwingUpDown": "off",
    "ep1.SwingLeftRight": "off",
    "ep1.Anion": false,
    "ep2.Power": false,
    "ep2.TargetTemp": 20,
    "ep3.Power": false,
    "ep3.FreshAirVolume": 50,
    "ep4.Power": false,
    "ep4.ZeroColdWater": false,
    "ep4.ZeroColdWaterDuration": 60,
    "ep4.ZeroColdWaterJog": false
  }
}
```

#### 欧瑞博集成空调V180 Pro



```JSON
{
  "description": "欧瑞博『集成空调 V180 Pro』暖通一体机 Profile：UART(serverId=246) 接入，五端点；能力与功能码 1:1 对应。未启用能耗统计。",
  "profileId": "ORV.HVAC.V180PRO",
  "basedOn": "ORV.HVAC.INTEGRATED",
  "modelId": "2000000891",
  "manufacturer": "ORVIBO",
  "protocol": "uart",
  "nameI18n": "device.hvac.v180pro",
  "overrides": {
    "ep1.AirConMode.values": [
      "cool",
      "heat",
      "fan",
      "dry",
      "quickHeat"
    ],
    "ep1.TargetTemp.range": {
      "min": 10,
      "max": 32
    },
    "ep1.TargetTemp.rangeByMode": {
      "dependsOn": "AirConMode",
      "ranges": {
        "cool": {
          "min": 16,
          "max": 32
        },
        "heat": {
          "min": 10,
          "max": 30
        },
        "quickHeat": {
          "min": 10,
          "max": 30
        }
      },
      "appliesWhen": [
        "cool",
        "heat",
        "quickHeat"
      ],
      "comment": "以产品手册为准：制冷 16~32℃、制热 10~30℃；功能码表 0x0C04 标注的 5~30℃ 为协议级范围，制冷上限按产品取 32℃。送风/除湿模式不支持温度设置。"
    },
    "ep2.TargetTemp.range": {
      "min": 10,
      "max": 30
    }
  },
  "disabledCaps": [
    "ep5.EnergyStat"
  ],
  "defaults": {
    "ep1.Power": false,
    "ep1.AirConMode": "cool",
    "ep1.TargetTemp": 26,
    "ep1.AcFanAuto": true,
    "ep1.AcFanLevel": 50,
    "ep1.SwingUpDown": "off",
    "ep1.SwingLeftRight": "off",
    "ep1.Anion": false,
    "ep2.Power": false,
    "ep2.TargetTemp": 20,
    "ep3.Power": false,
    "ep3.FreshAirVolume": 50,
    "ep4.Power": false,
    "ep4.ZeroColdWater": false,
    "ep4.ZeroColdWaterDuration": 60,
    "ep4.ZeroColdWaterJog": false
  }
}
```

### 5款窗帘Profile 实例化

#### 35 管状电机 ORV\.CURTAIN\.TUBULAR\.M0000000076\.json

```JSON
{
  "description": "欧瑞博『35 ZigBee 智能管状电机』：ZigBee，可设卷帘/百叶帘/斑马帘/香格里拉帘；百叶帘叶片0~180°、香格里拉0~90°（步距30°）；限位设置、微调、电机转向、查找设备。",
  "profileId": "ORV.CURTAIN.TUBULAR.M0000000076",
  "basedOn": "ORV.CURTAIN.TUBULAR",
  "modelId": "0000000076",
  "manufacturer": "ORVIBO",
  "protocol": "zigbee",
  "nameI18n": "device.curtain.tubular35",
  "overrides": {
    "ep1.CurtainType.values": [
      "rollerShade",
      "venetianBlind",
      "zebraBlind",
      "shangrila"
    ],
    "ep1.CurtainAngle.range": {
      "min": 0,
      "max": 180
    },
    "ep1.CurtainAngle.rangeByType": {
      "dependsOn": "CurtainType",
      "ranges": {
        "venetianBlind": {
          "min": 0,
          "max": 180
        },
        "shangrila": {
          "min": 0,
          "max": 90
        }
      },
      "appliesWhen": [
        "venetianBlind",
        "shangrila"
      ],
      "comment": "卷帘/斑马帘无叶片角度；百叶帘0~180°、香格里拉0~90°，步距30°。斑马帘用微调上/下(CurtainMicroAdjust)。"
    }
  },
  "defaults": {
    "ep1.CurtainReverse": false,
    "ep1.CurtainType": "rollerShade"
  }
}
```

#### 超静音电机 ORV\.CURTAIN\.MOTOR\.M428F8CAF93574815BE1A98FA6732C3EA\.json

```JSON
{
  "description": "欧瑞博『超静音电机（2025长续航版）』：ZigBee 开合帘，开/关/停 + 0~100% 行程 + 电机转向 + 查找设备。",
  "profileId": "ORV.CURTAIN.MOTOR.M428F8CAF93574815BE1A98FA6732C3EA",
  "basedOn": "ORV.CURTAIN.MOTOR",
  "modelId": "428f8caf93574815be1a98fa6732c3ea",
  "manufacturer": "ORVIBO",
  "protocol": "zigbee",
  "nameI18n": "device.curtain.silentMotor",
  "defaults": {
    "ep1.CurtainReverse": **false**
  }
}
```

#### 精筑系列智能窗帘电机ORV\.CURTAIN\.MOTOR\.M312680CF5CCA4130BCB34DBACDA8A413\.json

```JSON
{
  "description": "欧瑞博『精筑系列智能窗帘电机』：ZigBee 开合帘，开/关/停 + 0~100% 行程 + 电机转向 + 查找设备。",
  "profileId": "ORV.CURTAIN.MOTOR.M312680CF5CCA4130BCB34DBACDA8A413",
  "basedOn": "ORV.CURTAIN.MOTOR",
  "modelId": "312680cf5cca4130bcb34dbacda8a413",
  "manufacturer": "ORVIBO",
  "protocol": "zigbee",
  "nameI18n": "device.curtain.jingzhu",
  "defaults": {
    "ep1.CurtainReverse": **false**
  }
}
```

#### 银河系列智能窗帘电机（动力款） ORV\.CURTAIN\.MOTOR\.M43176A649EF44DBF94391E43936F82AC\.json

```JSON
{
  "description": "欧瑞博『银河系列智能窗帘电机（动力款）』：ZigBee 开合帘，开/关/停 + 0~100% 行程 + 电机转向 + 查找设备。",
  "profileId": "ORV.CURTAIN.MOTOR.M43176A649EF44DBF94391E43936F82AC",
  "basedOn": "ORV.CURTAIN.MOTOR",
  "modelId": "43176a649ef44dbf94391e43936f82ac",
  "manufacturer": "ORVIBO",
  "protocol": "zigbee",
  "nameI18n": "device.curtain.galaxyMotor",
  "defaults": {
    "ep1.CurtainReverse": **false**
  }
}
```

#### 3D光影智能窗帘二代ORV\.CURTAIN\.SHEER\.MBAF22111A0824E07A07514CB009D19F9\.json

```JSON
{
  "description": "欧瑞博『3D光影智能窗帘二代』：ZigBee 梦幻帘，开/关/停 + 0~100% 行程 + 叶片角度0~170° + 电机转向 + 查找设备。",
  "profileId": "ORV.CURTAIN.SHEER.MBAF22111A0824E07A07514CB009D19F9",
  "basedOn": "ORV.CURTAIN.SHEER",
  "modelId": "baf22111a0824e07a07514cb009d19f9",
  "manufacturer": "ORVIBO",
  "protocol": "zigbee",
  "nameI18n": "device.curtain.shadow3dV2",
  "overrides": {
    "ep1.CurtainAngle.range": {
      "min": 0,
      "max": 170
    }
  },
  "defaults": {
    "ep1.CurtainReverse": **false**
  }
}
```



---





## modelRegistry 注册中心

```JSON
{
  "description":"modelId 注册中心：维护设备 ZigBee modelId 与 OTSL profileId 的映射，入网阶段实例化设备的关键查找表。",
  "schemaVersion":"1.0",
  "registry":[
    {"manufacturer":"ORVIBO","modelId":"00000008e5","profileId":"ORV.LIGHT.CCT.M00000008E5"},
    {"manufacturer":"ORVIBO","modelId":"00000008e6","profileId":"ORV.LIGHT.CCT.M00000008E6"},
    {"manufacturer":"ORVIBO","modelId":"872bb12d20af472f865105c5f4dc9223","profileId":"ORV.LIGHT.CCT.M872BB12D20AF472F865105C5F4DC9223"},
    {"manufacturer":"ORVIBO","modelId":"0c33cbcd224345e2aede09ed62e40b24","profileId":"ORV.LIGHT.CCT.M0C33CBCD224345E2AEDE09ED62E40B24"},
    {"manufacturer":"ORVIBO","modelId":"f731c19a484c419282051494ceecd66a","profileId":"ORV.LIGHT.CCT.MF731C19A484C419282051494CEECD66A"},
    {"manufacturer":"ORVIBO","modelId":"13da53959fca4bc881242a39733ea7cc","profileId":"ORV.LIGHT.CCT.M13DA53959FCA4BC881242A39733EA7CC"},
    {"manufacturer":"ORVIBO","modelId":"f4cb9031811d437a8e7b102f010f1e3e","profileId":"ORV.LIGHT.CCT.MF4CB9031811D437A8E7B102F010F1E3E"},
    {"manufacturer":"ORVIBO","modelId":"0043f910a7374db48b27c25ee5ff77b9","profileId":"ORV.LIGHT.CCT.M0043F910A7374DB48B27C25EE5FF77B9"},
    {"manufacturer":"ORVIBO","modelId":"294339fdc9b04613bb6cf1569305b78c","profileId":"ORV.LIGHT.CCT.M294339FDC9B04613BB6CF1569305B78C"},
    {"manufacturer":"ORVIBO","modelId":"71b94d0309094d1e9c678e4c21bbf878","profileId":"ORV.LIGHT.CCT.M71B94D0309094D1E9C678E4C21BBF878"},
    {"manufacturer":"ORVIBO","modelId":"cb7ce9fe2cb147e69c5ea700b39b3d5b","profileId":"ORV.LIGHT.DIM.MCB7CE9FE2CB147E69C5EA700B39B3D5B"},
    {"manufacturer":"ORVIBO","modelId":"1a20628504bf48c88ed698fe96b7867c","profileId":"ORV.LIGHT.DIM.M1A20628504BF48C88ED698FE96B7867C"},
    {"manufacturer":"ORVIBO","modelId":"5c6f32d7da624e2ab1e328d5894e176d","profileId":"ORV.LIGHT.DIM.M5C6F32D7DA624E2AB1E328D5894E176D"},
    {"manufacturer":"ORVIBO","modelId":"a4bd2e25d87b4aca975d6e8101c03dbf","profileId":"ORV.LIGHT.CCT.MA4BD2E25D87B4ACA975D6E8101C03DBF"},

    {"manufacturer":"ORVIBO","modelId":"bb9f06044ad04f43aaeb9e6149e266a5","profileId":"ORV.SW.C1.1K"},
    {"manufacturer":"ORVIBO","modelId":"009ca2d0eaf64c868cedfd9039a5a196","profileId":"ORV.SW.C1.2K"},
    {"manufacturer":"ORVIBO","modelId":"cd2615bafa7d405585f816365c23bbd2","profileId":"ORV.SW.C1.3K"},
    {"manufacturer":"ORVIBO","modelId":"0c66001271c64df288302ba7b6821445","profileId":"ORV.SW.GAUSS.1K"},
    {"manufacturer":"ORVIBO","modelId":"ce6a00a00e1b43a8aa86b1ad41a7756a","profileId":"ORV.SW.GAUSS.2K"},
    {"manufacturer":"ORVIBO","modelId":"905b6bd1a1084147a4747aac37ed0677","profileId":"ORV.SW.GAUSS.3K"},
    {"manufacturer":"ORVIBO","modelId":"b46325fe44e44700bf8ec33fb9321d82","profileId":"ORV.SW.GAUSS.4K"},
    {"manufacturer":"ORVIBO","modelId":"b7313321dbe74da384d136a2a3fa2005","profileId":"ORV.SW.MIX.FB.1K"},
    {"manufacturer":"ORVIBO","modelId":"f0577b42058845d1941391d3f04f871a","profileId":"ORV.SW.MIX.FB.2K"},
    {"manufacturer":"ORVIBO","modelId":"f58591161f344ccea242688a6de7d25d","profileId":"ORV.SW.MIX.FB.3K"},
    {"manufacturer":"ORVIBO","modelId":"c2ea8c76f9fe40e5a7de5e8fb8dfb765","profileId":"ORV.SW.MIX.TL.4K"},
    {"manufacturer":"ORVIBO","modelId":"9ca229b547c64a53955da744243af0be","profileId":"ORV.SW.MIX.TL.1K"},
    {"manufacturer":"ORVIBO","modelId":"00f6229adae24939afe5f73696af8343","profileId":"ORV.SW.MIX.TL.2K"},
    {"manufacturer":"ORVIBO","modelId":"3cf4b48740314221971b12c03cce2f3d","profileId":"ORV.SW.MIX.TL.3K"},
    {"manufacturer":"ORVIBO","modelId":"68cd193365744ec6a0b2d6aa474f9e42","profileId":"ORV.SW.TP.1K"},
    {"manufacturer":"ORVIBO","modelId":"a25b2cdd8c7347d0b450e86815ecaaef","profileId":"ORV.SW.TP.2K"},
    {"manufacturer":"ORVIBO","modelId":"9ec2cfbbc04c479e99a6b683946f023c","profileId":"ORV.SW.TP.3K"},
    {"manufacturer":"ORVIBO","modelId":"0000000865","profileId":"ORV.SW.BACH.4K"},
    {"manufacturer":"ORVIBO","modelId":"0000000866","profileId":"ORV.SW.BACH.8K"},
    {"manufacturer":"ORVIBO","modelId":"0000000900","profileId":"ORV.SW.S1.2K"},
    {"manufacturer":"ORVIBO","modelId":"00000008fd","profileId":"ORV.SW.S1.4K"},
    {"manufacturer":"ORVIBO","modelId":"00000008ff","profileId":"ORV.SW.S1.8K"},
    {"manufacturer":"ORVIBO","modelId":"2810c2403b9c4a5db62cc62d1030d95e","profileId":"ORV.SW.INWALL.SF.2R"},
    {"manufacturer":"ORVIBO","modelId":"bbfed49c738948b989911f9f9f73d759","profileId":"ORV.SW.HIDDEN.NW.4K3R"}
  ],
  "fallbackRules":[
    {"prefix":"CCT-","profileId":"ORV.LIGHT.CCT.Generic"},
    {"prefix":"DIM-","profileId":"ORV.LIGHT.DIM.Generic"},
    {"prefix":"SW-1K","profileId":"ORV.SW.1K.Generic"},
    {"prefix":"PIR-","profileId":"ORV.SENSOR.PIR.Generic"}
  ]
}
```







---



## Mapping 池完整配置

### ZigBee Mapping文件 zigbee\.std\.json 

```JSON
[
  {
    "description": "Identify cluster 实现 FindDevice",
    "mappingId": "MAP.FindDevice.ZB.Std",
    "pid": "FindDevice",
    "protocol": "zigbee",
    "default": **true**,
    "downlink": {
      "cluster": "0x0003",
      "cmd": "0x00",
      "encodeExpr": "[low(10),high(10)]"
    }
  },
  {
    "description": "ZCL OnOff 标准 Power：开/关经 OnOff cluster 0x0006 命令下发（开灯 value=true→cmd 0x01 On、关灯 value=false→cmd 0x00 Off），非属性写，载荷为空；上行读 attr 0x0000。",
    "mappingId": "MAP.Power.ZB.Std",
    "pid": "Power",
    "protocol": "zigbee",
    "default": **true**,
    "downlink": {
      "cluster": "0x0006",
      "cmdMap": {
        "true": "0x01",
        "false": "0x00"
      },
      "payload": []
    },
    "uplink": {
      "cluster": "0x0006",
      "attr": "0x0000",
      "dataType": "bool",
      "decodeExpr": "raw"
    }
  },
  {
    "description": "Brightness",
    "mappingId": "MAP.Brightness.ZB.Std",
    "pid": "Brightness",
    "protocol": "zigbee",
    "default": **true**,
    "downlink": {
      "cluster": "0x0008",
      "cmd": "0x04",
      "encodeExpr": "[round(value*254/100),0x00,0x0A]"
    },
    "uplink": {
      "cluster": "0x0008",
      "attr": "0x0000",
      "decodeExpr": "round(raw*100/254)"
    }
  },
  {
    "description": "ColorTemp",
    "mappingId": "MAP.ColorTemp.ZB.Std",
    "pid": "ColorTemp",
    "protocol": "zigbee",
    "default": **true**
  },
  {
    "description": "PowerOnState",
    "mappingId": "MAP.PowerOnState.ZB.Std",
    "pid": "PowerOnState",
    "protocol": "zigbee",
    "default": **true**
  },
  {
    "description": "TransitionOnTime",
    "mappingId": "MAP.TransitionOnTime.ZB.Std",
    "pid": "TransitionOnTime",
    "protocol": "zigbee",
    "default": **true**
  },
  {
    "description": "TransitionOffTime",
    "mappingId": "MAP.TransitionOffTime.ZB.Std",
    "pid": "TransitionOffTime",
    "protocol": "zigbee",
    "default": **true**
  },
  {
    "description": "KeyPress 上报",
    "mappingId": "MAP.KeyPress.ZB.Std",
    "pid": "KeyPress",
    "protocol": "zigbee",
    "default": **true**
  },
  {
    "description": "Keys 自描述",
    "mappingId": "MAP.Keys.ZB.Std",
    "pid": "Keys",
    "protocol": "zigbee",
    "default": **true**
  },
  {
    "description": "ZCL Window Covering 开/关/停：cluster 0x0102，open→cmd 0x00(UpOpen)，close→0x01(DownClose)，stop→0x02(Stop)。",
    "mappingId": "MAP.CurtainAction.ZB.Std",
    "pid": "CurtainAction",
    "protocol": "zigbee",
    "default": **true**,
    "downlink": {
      "cluster": "0x0102",
      "cmdMap": {
        "open": "0x00",
        "close": "0x01",
        "stop": "0x02"
      },
      "payload": []
    }
  },
  {
    "description": "ZCL 行程百分比：下行 cmd 0x05(GoToLiftPercentage) 载荷[百分比]；上行 attr 0x0008(CurrentPositionLiftPercentage)。",
    "mappingId": "MAP.CurtainPosition.ZB.Std",
    "pid": "CurtainPosition",
    "protocol": "zigbee",
    "default": **true**,
    "downlink": {
      "cluster": "0x0102",
      "cmd": "0x05",
      "encodeExpr": "[value]"
    },
    "uplink": {
      "cluster": "0x0102",
      "attr": "0x0008",
      "dataType": "uint8",
      "decodeExpr": "raw"
    }
  },
  {
    "description": "ZCL 叶片角度↔倾斜百分比：下行 cmd 0x08(GoToTiltPercentage) 载荷[round(角度*100/rangeMax)]；上行 attr 0x0009。rangeMax 取 Profile 解析后的 CurtainAngle.range.max。",
    "mappingId": "MAP.CurtainAngle.ZB.Std",
    "pid": "CurtainAngle",
    "protocol": "zigbee",
    "default": **true**,
    "downlink": {
      "cluster": "0x0102",
      "cmd": "0x08",
      "encodeExpr": "[round(value*100/rangeMax)]"
    },
    "uplink": {
      "cluster": "0x0102",
      "attr": "0x0009",
      "decodeExpr": "round(raw*rangeMax/100)"
    }
  },
  {
    "description": "ZCL 电机转向：写 Mode 属性 0x0017(map8) bit0 ReversedMotorDirection。",
    "mappingId": "MAP.CurtainReverse.ZB.Std",
    "pid": "CurtainReverse",
    "protocol": "zigbee",
    "default": **true**,
    "downlink": {
      "cluster": "0x0102",
      "attrWrite": "0x0017",
      "dataType": "map8",
      "bit": 0,
      "encodeExpr": "value?1:0"
    },
    "uplink": {
      "cluster": "0x0102",
      "attr": "0x0017",
      "decodeExpr": "(raw&0x01)!=0"
    }
  },
  {
    "description": "窗帘帘类设置：ZigBee 厂商自定义（Orvibo）属性/命令，cluster 0x0102 厂商扩展；具体 manufacturerCode/cmd 待厂商规范确认。",
    "mappingId": "MAP.CurtainType.ZB.Mfg",
    "pid": "CurtainType",
    "protocol": "zigbee",
    "default": **true**,
    "mfgSpecific": **true**,
    "downlink": {
      "cluster": "0x0102",
      "note": "厂商自定义，设置卷帘/百叶帘/斑马帘/香格里拉帘"
    }
  },
  {
    "description": "窗帘限位设置：ZigBee 厂商自定义命令（设上/下限、清除）；标准 Window Covering 无对应命令，cmd 待厂商规范确认。",
    "mappingId": "MAP.CurtainLimitSet.ZB.Mfg",
    "pid": "CurtainLimitSet",
    "protocol": "zigbee",
    "default": **true**,
    "mfgSpecific": **true**,
    "downlink": {
      "cluster": "0x0102",
      "note": "厂商自定义限位命令"
    }
  },
  {
    "description": "窗帘微调：ZigBee 厂商自定义命令（微调上/下，斑马帘）；cmd 待厂商规范确认。",
    "mappingId": "MAP.CurtainMicroAdjust.ZB.Mfg",
    "pid": "CurtainMicroAdjust",
    "protocol": "zigbee",
    "default": **true**,
    "mfgSpecific": **true**,
    "downlink": {
      "cluster": "0x0102",
      "note": "厂商自定义微调命令"
    }
  }
]
```

### uart Mapping文件 uart\.hvac\.json 

```JSON
[
  {
    "description": "空调开关控制：功能码 0x0C01，下行 value?1:0（开=1/关=0），上行 raw!=0。",
    "mappingId": "MAP.Power.UART.AC",
    "pid": "Power",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C01",
    "dataType": "ushort",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value ? 1 : 0"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw != 0"
    }
  },
  {
    "description": "空调工作模式：功能码 0x0C05，按 valueMap 编码（cool=0/heat=1/fan=2/dry=3/quickHeat=4）。",
    "mappingId": "MAP.AirConMode.UART",
    "pid": "AirConMode",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C05",
    "dataType": "ushort",
    "length": 2,
    "access": "rw",
    "valueMap": {
      "cool": 0,
      "heat": 1,
      "fan": 2,
      "dry": 3,
      "quickHeat": 4
    },
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "valueMap[value]"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "valueMapInverse[raw]"
    }
  },
  {
    "description": "空调目标温度：功能码 0x0C04，下行 round(value*100)，上行 raw/100；温区制冷16~32/制热10~30℃。",
    "mappingId": "MAP.TargetTemp.UART.AC",
    "pid": "TargetTemp",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C04",
    "dataType": "short",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "round(value * 100)"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw / 100"
    }
  },
  {
    "description": "空调风速复合映射：功能码 0x0C02。0自动；100~200无级(值-100)。AcFanAuto/AcFanLevel 共编码。",
    "mappingId": "MAP.AcFan.UART",
    "pid": "AcFanLevel",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C02",
    "dataType": "ushort",
    "length": 2,
    "access": "rw",
    "composite": **true**,
    "pids": [
      "AcFanAuto",
      "AcFanLevel"
    ],
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "AcFanAuto ? 0 : (100 + AcFanLevel)"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw==0 ? {AcFanAuto:true} : (raw>=100 ? {AcFanAuto:false, AcFanLevel:(raw-100<1?1:raw-100)} : {AcFanAuto:false, AcFanLevel:raw})"
    }
  },
  {
    "description": "设定上下扫风：功能码 0x0C08，off=0/swing=1/pos1~5=2~6。",
    "mappingId": "MAP.SwingUpDown.UART",
    "pid": "SwingUpDown",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C08",
    "dataType": "ushort",
    "length": 2,
    "access": "rw",
    "valueMap": {
      "off": 0,
      "swing": 1,
      "pos1": 2,
      "pos2": 3,
      "pos3": 4,
      "pos4": 5,
      "pos5": 6
    },
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "valueMap[value]"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "valueMapInverse[raw]"
    }
  },
  {
    "description": "设定左右扫风：功能码 0x0C09，off=0/swing=1/pos1~5=2~6。",
    "mappingId": "MAP.SwingLeftRight.UART",
    "pid": "SwingLeftRight",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C09",
    "dataType": "ushort",
    "length": 2,
    "access": "rw",
    "valueMap": {
      "off": 0,
      "swing": 1,
      "pos1": 2,
      "pos2": 3,
      "pos3": 4,
      "pos4": 5,
      "pos5": 6
    },
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "valueMap[value]"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "valueMapInverse[raw]"
    }
  },
  {
    "description": "风盘清洁时间：功能码 0x0C07，64位时间戳(秒)直传。",
    "mappingId": "MAP.FanCoilCleanTime.UART",
    "pid": "FanCoilCleanTime",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C07",
    "dataType": "long",
    "length": 8,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw"
    }
  },
  {
    "description": "负离子杀菌开关：功能码 0x0332，下行 value?1:0，上行 raw!=0。",
    "mappingId": "MAP.Anion.UART",
    "pid": "Anion",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0332",
    "dataType": "ushort",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value ? 1 : 0"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw != 0"
    }
  },
  {
    "description": "地暖开关控制：功能码 0x0C11，下行 value?1:0，上行 raw!=0。",
    "mappingId": "MAP.Power.UART.FH",
    "pid": "Power",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C11",
    "dataType": "short",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value ? 1 : 0"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw != 0"
    }
  },
  {
    "description": "地暖目标温度：功能码 0x0C14，下行 round(value*100)，上行 raw/100；范围10~30℃。",
    "mappingId": "MAP.TargetTemp.UART.FH",
    "pid": "TargetTemp",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C14",
    "dataType": "short",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "round(value * 100)"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw / 100"
    }
  },
  {
    "description": "室内温度上传（只读）：功能码 0x0C03，上行 raw/100。",
    "mappingId": "MAP.CurrentTemp.UART",
    "pid": "CurrentTemp",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C03",
    "dataType": "short",
    "length": 2,
    "access": "r",
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw / 100"
    }
  },
  {
    "description": "室内湿度上传（只读）：功能码 0x0502，上行 raw（0~100%）。",
    "mappingId": "MAP.Humidity.UART",
    "pid": "Humidity",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0502",
    "dataType": "short",
    "length": 2,
    "access": "r",
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw"
    }
  },
  {
    "description": "新风开关机：功能码 0x0C21，下行 value?1:0，上行 raw!=0。",
    "mappingId": "MAP.Power.UART.FA",
    "pid": "Power",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C21",
    "dataType": "ushort",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value ? 1 : 0"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw != 0"
    }
  },
  {
    "description": "新风设定风档：功能码 0x0C22，1~100 直传。",
    "mappingId": "MAP.FreshAirVolume.UART",
    "pid": "FreshAirVolume",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C22",
    "dataType": "ushort",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw"
    }
  },
  {
    "description": "新风滤网清洗重置：功能码 0x0C25，命令固定写 1。",
    "mappingId": "MAP.FilterReset.UART",
    "pid": "FilterReset",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0C25",
    "dataType": "ushort",
    "length": 2,
    "access": "w",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "1"
    }
  },
  {
    "description": "热水功能开关：功能码 0x1801，下行 value?1:0，上行 raw!=0。",
    "mappingId": "MAP.Power.UART.WH",
    "pid": "Power",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x1801",
    "dataType": "short",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value ? 1 : 0"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw != 0"
    }
  },
  {
    "description": "零冷水运行开关：功能码 0x1804，下行 value?1:0，上行 raw!=0。",
    "mappingId": "MAP.ZeroColdWater.UART",
    "pid": "ZeroColdWater",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x1804",
    "dataType": "short",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value ? 1 : 0"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw != 0"
    }
  },
  {
    "description": "零冷水工作时长：功能码 0x1805，60~360min 直传；0xFFFF=永久。",
    "mappingId": "MAP.ZeroColdWaterDuration.UART",
    "pid": "ZeroColdWaterDuration",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x1805",
    "dataType": "short",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw"
    }
  },
  {
    "description": "零冷水点动开关：功能码 0x180B，下行 value?1:0，上行 raw!=0。",
    "mappingId": "MAP.ZeroColdWaterJog.UART",
    "pid": "ZeroColdWaterJog",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x180B",
    "dataType": "short",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value ? 1 : 0"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw != 0"
    }
  },
  {
    "description": "压缩机频率设置/上报：功能码 0x045D，双向，20~120Hz 直传。",
    "mappingId": "MAP.CompressorFreq.UART",
    "pid": "CompressorFreq",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x045D",
    "dataType": "short",
    "length": 2,
    "access": "rw",
    "downlink": {
      "cmdType": "0x17",
      "cmdId": "0x0002",
      "encodeExpr": "value"
    },
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw"
    }
  },
  {
    "description": "主机故障码上报（只读）：功能码 0x0402，2×N 字节。",
    "mappingId": "MAP.FaultAlarm.UART",
    "pid": "FaultAlarm",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0402",
    "dataType": "uchar[]",
    "length": 2,
    "access": "r",
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "pairs(bytes) -> [{addr, code}]（每 2 字节：byte1 主机地址、byte2 故障码1~66）"
    }
  },
  {
    "description": "能耗统计上报（只读）：功能码 0x045A，上行 raw/10（0.1kW·h 精度）。",
    "mappingId": "MAP.EnergyStat.UART",
    "pid": "EnergyStat",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x045A",
    "dataType": "uint",
    "length": 4,
    "access": "r",
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw / 10"
    }
  },
  {
    "description": "主机运行模式上报（只读）：功能码 0x043B，3字节[主机地址, 状态码0~14]。",
    "mappingId": "MAP.HostRunMode.UART",
    "pid": "HostRunMode",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x043B",
    "dataType": "short",
    "length": 3,
    "access": "r",
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw & 0xFFFF（取 byte2_3 状态码，丢弃 byte1 主机地址）"
    }
  },
  {
    "description": "室外温度上报（只读）：功能码 0x0454，上行 raw/10，范围-40~70℃。",
    "mappingId": "MAP.OutdoorTemp.UART",
    "pid": "OutdoorTemp",
    "protocol": "uart",
    "default": **false**,
    "serviceId": "0x000000F6",
    "attrId": "0x0454",
    "dataType": "short",
    "length": 2,
    "access": "r",
    "uplink": {
      "cmdType": "0x18",
      "decodeExpr": "raw / 10"
    }
  }
]
```



---



## 多语言包（i18n/zh\-CN\.json）

```JSON
{
   "device.panel": "开关面板",
  "device.key.n1": "按键1",
  "device.key.n2": "按键2",
  "device.key.n3": "按键3",
  "device.key.n4": "按键4",
  "device.key.n5": "按键5",
  "device.key.n6": "按键6",
  "device.key.n7": "按键7",
  "device.key.n8": "按键8",
  "device.relay.n1": "回路1",
  "device.relay.n2": "回路2",
  "device.relay.n3": "回路3",
  "device.relay.n4": "回路4",
  "device.switch.1key": "一键智能开关",
  "device.switch.2key": "两键智能开关",
  "device.switch.3key": "三键智能开关",
  "device.switch.4key": "四键智能开关",
  "device.switch.6key4relay": "六键四路智能开关",
  "device.switch.8key4relay": "八键四路智能开关",
  "device.switch.4key3relay": "四键三路智能开关",
  "device.switch.relay2": "两路继电器开关模块",
  "device.switch.c1.1key": "经典系列智能开关C1（一开）",
  "device.switch.c1.2key": "经典系列智能开关C1（二开）",
  "device.switch.c1.3key": "经典系列智能开关C1（三开）",
  "device.switch.gauss.1key": "高斯智能开关（一开）",
  "device.switch.gauss.2key": "高斯智能开关（二开）",
  "device.switch.gauss.3key": "高斯智能开关（三开）",
  "device.switch.gauss.4key": "高斯智能开关（四开）",
  "device.switch.mixFb.1key": "MixSwitch 智能开关（一开）",
  "device.switch.mixFb.2key": "MixSwitch 智能开关（二开）",
  "device.switch.mixFb.3key": "MixSwitch 智能开关（三开）",
  "device.switch.mixTl.1key": "MixSwitch 智能开关（一开）",
  "device.switch.mixTl.2key": "MixSwitch 智能开关（二开）",
  "device.switch.mixTl.3key": "MixSwitch 智能开关（三开）",
  "device.switch.mixTl.4key": "MixSwitch 智能开关（四开）",
  "device.switch.tp.1key": "Touch Pro 智能开关（一开）",
  "device.switch.tp.2key": "Touch Pro 智能开关（二开）",
  "device.switch.tp.3key": "Touch Pro 智能开关（三开）",
  "device.switch.bach.4key": "MixSwitch · Bach 智能开关（四键）",
  "device.switch.bach.8key": "MixSwitch · Bach 智能开关（八键）",
  "device.switch.s1.2key": "银河智能开关 S1（二键）",
  "device.switch.s1.4key": "银河智能开关 S1（四键）",
  "device.switch.s1.8key": "银河智能开关 S1（八键）",
  "device.switch.inwallSf": "智能开关（入墙式）单火版",
  "device.switch.hiddenNw": "隐藏式零火线开关（国标版）",
  "device.light.basic": "普通灯",
  "device.light.dim": "调光灯",
  "device.light.cct": "色温灯",
  "device.light.rgbw": "全彩灯",
  "device.light.galaxySpot": "银河智能柔光射灯",
  "device.light.galaxyDownlight": "银河智能柔光筒灯",
  "device.light.cangqiongLite": "苍穹 lite 吸顶灯",
  "device.light.antiglareS3": "防眩智能射灯 S3",
  "device.light.stripCtrlV2": "智能灯带控制器二代",
  "device.light.magneticS": "智能磁吸射灯（S 系列）",
  "device.light.antiglareS5": "防眩智能射灯 S5",
  "device.light.slimDownlightS3": "超薄智能筒灯 S3",
  "device.light.s0Spot": "S0 智能射灯",
  "device.light.s0Downlight": "S0 智能筒灯",
  "device.light.dimModule": "智能调光模块",
  "device.light.antiglareSoftSpot": "防眩智能射灯（柔光系列）",
  "device.light.antiglareSoftDownlight": "防眩智能筒灯（柔光系列）",
  "device.light.grilleS10": "智能格栅灯 S10",
  "device.fan": "风扇",
  "device.curtain.double": "对开窗帘",
  "device.curtain.roller": "卷帘",
  "device.curtain.venetian": "百叶窗",
  "device.aircon": "空调",
  "device.heating": "地暖",
  "device.waterheater": "热水器",
  "device.freshair": "新风系统",
  "device.sensor.pir": "人体红外传感器",
  "device.sensor.presence": "人体存在传感器",
  "device.sensor.contact": "门窗传感器",
  "device.sensor.thp": "温湿度传感器",
  "device.sos": "紧急按钮",
  "device.smoke": "烟雾报警器",
  "cap.findDevice": "查找设备",
  "cap.online": "在线状态",
  "cap.power": "开关",
  "cap.brightness": "亮度",
  "cap.colorTemp": "色温",
  "cap.colorRgb": "颜色",
  "cap.colorMode": "色彩模式",
  "cap.lightScene": "灯光场景",
  "cap.powerOnState": "断电记忆",
  "cap.transitionOnTime": "缓亮时长",
  "cap.transitionOffTime": "缓灭时长",
  "cap.relay": "继电器",
  "cap.ledIndicator": "指示灯",
  "cap.keys": "按键配置",
  "cap.keyPress": "按键事件",
  "cap.keyBinding": "按键绑定",
  "cap.fanSpeed": "风速",
  "cap.fanMode": "风扇模式",
  "cap.fanOscillate": "摆头",
  "cap.fanTimer": "定时关机",
  "cap.curtainPosition": "窗帘位置",
  "cap.curtainAction": "窗帘动作",
  "cap.curtainAngle": "叶片角度",
  "cap.curtainReverse": "方向反转",
  "cap.curtainType": "窗帘类型",
  "cap.curtainPanelWidth": "叶片宽度",
  "cap.airConMode": "空调模式",
  "cap.targetTemp": "设定温度",
  "cap.currentTemp": "当前温度",
  "cap.airConFanSpeed": "空调风速",
  "cap.swingMode": "摆风模式",
  "cap.ecoMode": "节能模式",
  "cap.heatingMode": "地暖模式",
  "cap.heatingWaterTemp": "地暖水温",
  "cap.childLock": "童锁",
  "cap.waterTemp": "水温",
  "cap.waterMode": "热水模式",
  "cap.waterRemain": "剩余热量",
  "cap.freshAirMode": "新风模式",
  "cap.freshAirSpeed": "新风风量",
  "cap.filterLife": "滤网寿命",
  "cap.pm25": "PM2.5",
  "cap.co2": "CO2 浓度",
  "cap.heatExchange": "热交换",
  "cap.motion": "移动侦测",
  "cap.presence": "人体存在",
  "cap.illuminance": "照度",
  "cap.presenceDistance": "人体距离",
  "cap.presenceSensitivity": "灵敏度",
  "cap.contactState": "门磁状态",
  "cap.tamperAlarm": "防拆告警",
  "cap.humidity": "湿度",
  "cap.temperature": "温度",
  "cap.sosAlarm": "SOS 告警",
  "cap.smokeAlarm": "烟雾告警",
  "cap.smokeDensity": "烟雾浓度",
  "cap.selfTest": "自检",
  "cap.batteryLevel": "电池电量",
  "cap.lowBattery": "低电量告警",
  "cap.faultAlarm": "故障告警",
  "device.hvac.integrated": "集成空调",
  "device.hvac.s350l": "欧瑞博集成空调S350L",
  "device.hvac.v180pro": "欧瑞博集成空调V180 Pro",
  "device.hvac.ac": "空调",
  "device.hvac.fh": "地暖",
  "device.hvac.fa": "新风",
  "device.hvac.wh": "热水器",
  "device.hvac.host": "暖通主机",
  "cap.anion": "负离子杀菌",
  "cap.acFanAuto": "自动风",
  "cap.acFanLevel": "风速",
  "cap.zeroColdWater": "零冷水周期运行",
  "cap.filterReset": "滤网清洗重置",
  "cap.freshAirVolume": "新风风速",
  "cap.energyStat": "累计能耗",
  "cap.outdoorTemp": "室外温度",
  "cap.hostRunMode": "主机运行状态",
  "cap.swingUpDown": "上下扫风",
  "cap.swingLeftRight": "左右扫风",
  "cap.fanCoilCleanTime": "风盘清洁时间",
  "cap.zeroColdWaterJog": "零冷水点动",
  "cap.zeroColdWaterDuration": "零冷水工作时长",
  "cap.compressorFreq": "压缩机频率",
  "device.curtain.motor": "开合帘电机",
  "device.curtain.tubular": "管状电机",
  "device.curtain.sheer": "梦幻帘",
  "device.curtain.galaxyMotor": "银河系列智能窗帘电机（动力款）",
  "device.curtain.tubular35": "35 ZigBee 智能管状电机",
  "device.curtain.shadow3dV2": "3D光影智能窗帘二代",
  "device.curtain.jingzhu": "精筑系列智能窗帘电机",
  "device.curtain.silentMotor": "超静音电机（2025长续航版）",
  "cap.curtainLimitSet": "限位设置",
  "cap.curtainMicroAdjust": "微调"
}
```



---



## 通信报文规范



- 入网：批量 `newDeviceFound`  

- 设备创建：`deviceCreate` 含 `endpoint`, `mac`, `capMappings`  

- 控制：`{"msgType":"propertySet","deviceId":"...","params":{"Power":true}}`

---



## APP 端渲染



- 面板与继电器分开展示，继电器按灯呈现。

---



## 落地路线与风险



|风险|应对|
|---|---|
|网关需解析 capMappings|固件升级，建立 pid→mappingIdx 快速表|
|旧设备未上报 KeyPress|灰度升级|



---



## 设计闭环对照表



|需求|落地点|
|---|---|
|newDeviceFound 数组，仅 modelId、mac|6\.3 节|
|deviceCreate 含 mac、endpoint、capMappings|6\.4 节|
|继电器建模为灯，使用 Power|模板与 Profile|
|Mapping id 在实例化时指定|deviceCreate\.capMappings 字段|

## 暖通集成设备 UART 无代码转换（集成空调 S350L / V180 Pro）

本章把暖通一体机（集成空调）接入 OTSL，依据《ORVIBO 通用串行接口设备协议》（帧定义）与《物模型服务接口说明》§2\.8 \`serverId = 246\` 暖通服务的\*\***功能码表**\*\*，实现 OTSL ↔ 串口报文的无代码双向转换。



\\\> \*\***核心原则：功能码 = 物模型属性。**\*\* §2\.8 表中的每一个功能码（如 \`0x0C01\`、\`0x0332\`）就是物模型里的一个原子能力（pid）。本章每个 pid 与一个功能码严格 1:1 对应；UART Mapping 只是把 pid 绑定到对应功能码（attrId）。复用既有 caps/template/profile/mapping 四层机制，\*\***不修改任何转换引擎代码**\*\*。

### 24\.1 产品与端点模型



|产品名称|modelId|通讯|profileId|
|---|---|---|---|
|欧瑞博集成空调 S350L|`200000088B`|串口 UART|`ORV.HVAC.S350L`|
|欧瑞博集成空调 V180 Pro|`2000000891`|串口 UART|`ORV.HVAC.V180PRO`|







单 UART 物理设备入网后由云端展开为 5 个端点子设备，每端点的能力集 = 该子系统在 §2\.8 表中的一组功能码：







|ep|deviceType|端点能力（= 对应功能码）|
|---|---|---|
|1 空调|`AirConditioner`<br>|Power\(0C01\)、AirConMode\(0C05\)、TargetTemp\(0C04\)、AcFanAuto\+AcFanLevel\(0C02\)、SwingUpDown\(0C08\)、SwingLeftRight\(0C09\)、Anion\(0332\)、FanCoilCleanTime\(0C07\)、CurrentTemp\(0C03\)、Humidity\(0502\)|
|2 地暖|`FloorHeating`|Power\(0C11\)、TargetTemp\(0C14\)、CurrentTemp\(0C03\)、Humidity\(0502\)|
|3 新风|`FreshAir`|Power\(0C21\)、FreshAirVolume\(0C22\)、FilterReset\(0C25\)|
|4 热水|`WaterHeater`|Power\(1801\)、ZeroColdWater\(1804\)、ZeroColdWaterDuration\(1805\)、ZeroColdWaterJog\(180B\)|
|5 主机|`HvacHost`|CompressorFreq\(045D\)、FaultAlarm\(0402\)、EnergyStat\(045A\)、HostRunMode\(043B\)、OutdoorTemp\(0454\)|







\\\> V180 Pro 未启用能耗统计，用 Profile `disabledCaps:["ep5.EnergyStat"]` 裁剪。







### 24\.2 UART 帧结构与暖通服务（serverId = 246）







帧格式（沿用《通用串行接口设备协议》V2\.1\.x；Mapping 仅负责 cmdPayload 中的功能码 TLV，帧封装与 CRC8 由 UART 传输层统一处理）：



```Plain Text
┌──────┬─────────┬────────┬──────────────┬─────┬─────────┬──────────┬────────┐
│ head │ address │ header │ payloadLen   │ fsn │ cmdType │ cmdPayload│ check  │
│ 0xA5 │ 1B      │ 0x05   │ 2B(低,高)     │ 1B  │ 1B      │ N B       │ CRC8   │
└──────┴─────────┴────────┴──────────────┴─────┴─────────┴──────────┴────────┘
header=0x05 → 2 字节 payloadLen + 1 字节 fsn；payloadLen = len(cmdType)+len(cmdPayload)
check = CRC8（poly=0x07, init=0x00, 无反转, 计算区间 head..cmdPayload）
```



暖通控制 \`serverId = 246 = 0x000000F6\`，经 \`EXEC\_COMMAND\(0x17\)\` 承载：写命令 ID \`0x0002\`、读命令 ID \`0x0004\`、上报 cmdType \`0x18\`。EXEC\_COMMAND 载荷：\`serviceId\(4B\)\+cmdId\(2B\)\+valueLen\(2B\)\+功能码TLV\.\.\.\`；\*\***功能码 TLV**\*\*：\`功能码\(2B\)\+内容长度\(2B\)\+内容\(NB\)\`。







#### 24\.2\.1 值编解码：功能码内容怎么填（valueExpr / decodeExpr）







每条 UART Mapping \*\***显式**\*\*给出功能码内容（TLV 的「内容」字节）如何由 OTSL 值算出，避免任何隐式约定：



- `downlink.valueExpr`：OTSL 能力值 → 功能码内容整数（下发/写）。

- `uplink.decodeExpr`：功能码内容整数 `raw` → OTSL 能力值（上报/读）。

\- 该整数再按 \`dataType\`/\`length\` \*\***大端**\*\*编码进 TLV 内容（\`short\` 有符号、\`ushort\` 无符号；如 26℃→2600→\`0a 28\`）。







以「开空调」为例 —— `MAP.Power.UART.AC`（功能码 `0x0C01`）明确写出「开填 1、关填 0」：



```JSON
{
  "description": "空调开关控制：功能码 0x0C01，下行 value?1:0（开=1/关=0），上行 raw!=0。",
  "mappingId": "MAP.Power.UART.AC", "pid": "Power", "protocol": "uart", "default": false,
  "serviceId": "0x000000F6", "attrId": "0x0C01", "dataType": "ushort", "length": 2, "access": "rw",
  "downlink": { "cmdType": "0x17", "cmdId": "0x0002", "valueExpr": "value ? 1 : 0" },
  "uplink":   { "cmdType": "0x18", "decodeExpr": "raw != 0" }
}
```



\\\> 因此「开空调」`{"Power":true}` → `valueExpr` 得 `1` → 0x0C01 内容 `00 01`；「关」→ `0`→`00 00`。各编解码形态：



|形态|downlink\.valueExpr|uplink\.decodeExpr|示例功能码|
|---|---|---|---|
|布尔|`value ? 1 : 0`|`raw != 0`|0C01 开关、0332 负离子、1804 零冷水|
|缩放|`round(value * 100)`|`raw / 100`|0C04 温度\(×100\)、045A 能耗\(×10\)|
|枚举|`valueMap[value]`|`valueMapInverse[raw]`（配 `valueMap` 表）|0C05 模式、0C08 扫风|
|直传|`value`|`raw`|0C22 新风风档、045D 压缩机频率|
|只读|（无 downlink）|仅 `decodeExpr`|0C03 室温、0454 室外温度|
|复合|多能力共编码，见 24\.5|返回多能力对象|0C02 风速|







### 24\.3 功能码 ↔ pid 1:1 映射总表







下表直接复刻 §2\.8 功能码表，每个功能码对应一个 pid 与一条 UART Mapping：







|子系统|pid|功能码|类型|转换|mappingId|
|---|---|---|---|---|---|
|空调|Power|0C01|ushort|bool|MAP\.Power\.UART\.AC|
|空调|AirConMode|0C05|ushort|cool0/heat1/fan2/dry3/quickHeat4|MAP\.AirConMode\.UART|
|空调|TargetTemp|0C04|short|×100|MAP\.TargetTemp\.UART\.AC|
|空调|AcFanAuto\+AcFanLevel|0C02|ushort|复合：0自动 / 100\~200无级\(值\-100\)|MAP\.AcFan\.UART|
|空调|SwingUpDown|0C08|ushort|off0/swing1/pos12/pos23/pos34|MAP\.SwingUpDown\.UART|
|空调|SwingLeftRight|0C09|ushort|off0/swing1/pos12/pos23/pos34|MAP\.SwingLeftRight\.UART|
|空调|FanCoilCleanTime|0C07|long|直传|MAP\.FanCoilCleanTime\.UART|
|空调|Anion|0332|ushort|bool|MAP\.Anion\.UART|
|地暖|Power|0C11|short|bool|MAP\.Power\.UART\.FH|
|地暖|TargetTemp|0C14|short|×100|MAP\.TargetTemp\.UART\.FH|
|空调/地暖|CurrentTemp|0C03|short|×100，只读|MAP\.CurrentTemp\.UART|
|空调/地暖|Humidity|0502|short|直传，只读|MAP\.Humidity\.UART|
|新风|Power|0C21|ushort|bool|MAP\.Power\.UART\.FA|
|新风|FreshAirVolume|0C22|ushort|直传|MAP\.FreshAirVolume\.UART|
|新风|FilterReset|0C25|ushort|直传|MAP\.FilterReset\.UART|
|热水|Power|1801|short|bool|MAP\.Power\.UART\.WH|
|热水|ZeroColdWater|1804|short|bool|MAP\.ZeroColdWater\.UART|
|热水|ZeroColdWaterDuration|1805|short|直传|MAP\.ZeroColdWaterDuration\.UART|
|热水|ZeroColdWaterJog|180B|short|bool|MAP\.ZeroColdWaterJog\.UART|
|主机|CompressorFreq|045D|short|直传|MAP\.CompressorFreq\.UART|
|主机|FaultAlarm|0402|uchar\[\]|直传，只读|MAP\.FaultAlarm\.UART|
|主机|EnergyStat|045A|uint|×10，只读|MAP\.EnergyStat\.UART|
|主机|HostRunMode|043B|short|直传，只读|MAP\.HostRunMode\.UART|
|主机|OutdoorTemp|0454|short|×10，只读|MAP\.OutdoorTemp\.UART|







### 24\.4 制冷/制热温区（目标温度 0x0C04）







空调具备制冷与制热两种功能，\*\***两种模式下目标温度可调范围不同**\*\*。按产品手册：制冷 16\~32℃、制热 10\~30℃（步进 0\.5℃）。OTSL 用 Profile \`overrides\` 的 \`epN\.TargetTemp\.rangeByMode\` 表达「随模式变化的取值范围」，APP/校验按当前 \`AirConMode\` 选取允许区间：



```JSON
{
  "ep1.TargetTemp.range": { "min": 10, "max": 32 },
  "ep1.TargetTemp.rangeByMode": {
    "dependsOn": "AirConMode",
    "ranges": { "cool": { "min": 16, "max": 32 }, "heat": { "min": 10, "max": 30 }, "quickHeat": { "min": 10, "max": 30 } },
    "appliesWhen": ["cool", "heat", "quickHeat"],
    "comment": "以产品手册为准：制冷 16~32℃、制热 10~30℃；功能码表 0x0C04 标注的 5~30℃ 为协议级范围，制冷上限按产品取 32℃。送风/除湿模式不支持温度设置。"
  }
}
```



\\\> `range` 为产品并集（10\~32）用于通用校验；`rangeByMode` 给出各模式精确区间。功能码 0x0C04 下发时实际值×100（如 26℃→0x0A28）。AirConMode 取值含 `quickHeat`（功能码 0x0C05=0x04 快速制热）。







### 24\.5 风速：自动 \+ 无级（复合映射到功能码 0x0C02）







功能码 0x0C02「空调风速/模式配置」把自动与无级编码进同一功能码（0\~99 风机模式，0=自动；100\~200 无级风速，值\-100）。OTSL 用两个协同能力表达，通过\*\***复合映射**\*\* \`MAP\.AcFan\.UART\` 共同编码到 0x0C02：



- `AcFanAuto`（bool）：`true` → 0x0C02 = 0（自动）；

- `AcFanLevel`（1\~100%）：仅 `AcFanAuto=false` 时生效 → 0x0C02 = 100 \+ AcFanLevel。

```JSON
{
  "mappingId": "MAP.AcFan.UART", "protocol": "uart", "default": false, "composite": true,
  "pid": "AcFanLevel", "pids": ["AcFanAuto", "AcFanLevel"],
  "serviceId": "0x000000F6", "attrId": "0x0C02", "dataType": "ushort", "length": 2, "access": "rw",
  "downlink": { "cmdType": "0x17", "cmdId": "0x0002", "valueExpr": "AcFanAuto ? 0 : (100 + AcFanLevel)" },
  "uplink": { "cmdType": "0x18", "decodeExpr": "raw==0 ? {AcFanAuto:true} : (raw>=100 ? {AcFanAuto:false, AcFanLevel:(raw-100<1?1:raw-100)} : {AcFanAuto:false, AcFanLevel:raw})" }
}
```



\\\> 复合映射沿用同一套 `downlink.valueExpr`/`uplink.decodeExpr`：`valueExpr` 读取 AcFanAuto/AcFanLevel 两个能力算出 0x0C02 内容；`decodeExpr` 把上报值一次还原成两能力对象。



\\\> 模板中 `ep1.AcFanAuto` 与 `ep1.AcFanLevel` 均绑定到同一个 `MAP.AcFan.UART`；上行 0x0C02 一次解码同时还原两个能力值。







### 24\.6 集成空调品类模板 templates/hvacIntegrated\.json



```JSON
{
  "description": "集成空调（暖通一体机）品类模板：单 UART 设备展开为 空调/地暖/新风/热水/主机 五个端点子设备。每个端点能力与暖通服务(serverId=246)的功能码一一对应，通过 capMappings 绑定 UART 映射实现无代码转换。空调风速 AcFanAuto+AcFanLevel 共映射到功能码 0x0C02，目标温度功能码 0x0C04 范围 5~30℃。",
  "templateId": "ORV.HVAC.INTEGRATED",
  "category": "HVAC",
  "nameI18n": "device.hvac.integrated",
  "icon": "hvac",
  "protocol": "uart",
  "endpoints": [
    {
      "ep": 1,
      "deviceType": "AirConditioner",
      "subDeviceType": "AirConditioner",
      "nameI18n": "device.hvac.ac",
      "caps": [
        "Power",
        "AirConMode",
        "TargetTemp",
        "AcFanAuto",
        "AcFanLevel",
        "SwingUpDown",
        "SwingLeftRight",
        "Anion",
        "FanCoilCleanTime",
        "CurrentTemp",
        "Humidity"
      ]
    },
    {
      "ep": 2,
      "deviceType": "FloorHeating",
      "subDeviceType": "FloorHeating",
      "nameI18n": "device.hvac.fh",
      "caps": [
        "Power",
        "TargetTemp",
        "CurrentTemp",
        "Humidity"
      ]
    },
    {
      "ep": 3,
      "deviceType": "FreshAir",
      "subDeviceType": "FreshAir",
      "nameI18n": "device.hvac.fa",
      "caps": [
        "Power",
        "FreshAirVolume",
        "FilterReset"
      ]
    },
    {
      "ep": 4,
      "deviceType": "WaterHeater",
      "subDeviceType": "WaterHeater",
      "nameI18n": "device.hvac.wh",
      "caps": [
        "Power",
        "ZeroColdWater",
        "ZeroColdWaterDuration",
        "ZeroColdWaterJog"
      ]
    },
    {
      "ep": 5,
      "deviceType": "HvacHost",
      "subDeviceType": "HvacHost",
      "nameI18n": "device.hvac.host",
      "caps": [
        "CompressorFreq",
        "FaultAlarm",
        "EnergyStat",
        "HostRunMode",
        "OutdoorTemp"
      ]
    }
  ],
  "capMappings": {
    "ep1.Power": "MAP.Power.UART.AC",
    "ep1.AirConMode": "MAP.AirConMode.UART",
    "ep1.TargetTemp": "MAP.TargetTemp.UART.AC",
    "ep1.AcFanAuto": "MAP.AcFan.UART",
    "ep1.AcFanLevel": "MAP.AcFan.UART",
    "ep1.SwingUpDown": "MAP.SwingUpDown.UART",
    "ep1.SwingLeftRight": "MAP.SwingLeftRight.UART",
    "ep1.Anion": "MAP.Anion.UART",
    "ep1.FanCoilCleanTime": "MAP.FanCoilCleanTime.UART",
    "ep1.CurrentTemp": "MAP.CurrentTemp.UART",
    "ep1.Humidity": "MAP.Humidity.UART",
    "ep2.Power": "MAP.Power.UART.FH",
    "ep2.TargetTemp": "MAP.TargetTemp.UART.FH",
    "ep2.CurrentTemp": "MAP.CurrentTemp.UART",
    "ep2.Humidity": "MAP.Humidity.UART",
    "ep3.Power": "MAP.Power.UART.FA",
    "ep3.FreshAirVolume": "MAP.FreshAirVolume.UART",
    "ep3.FilterReset": "MAP.FilterReset.UART",
    "ep4.Power": "MAP.Power.UART.WH",
    "ep4.ZeroColdWater": "MAP.ZeroColdWater.UART",
    "ep4.ZeroColdWaterDuration": "MAP.ZeroColdWaterDuration.UART",
    "ep4.ZeroColdWaterJog": "MAP.ZeroColdWaterJog.UART",
    "ep5.CompressorFreq": "MAP.CompressorFreq.UART",
    "ep5.FaultAlarm": "MAP.FaultAlarm.UART",
    "ep5.EnergyStat": "MAP.EnergyStat.UART",
    "ep5.HostRunMode": "MAP.HostRunMode.UART",
    "ep5.OutdoorTemp": "MAP.OutdoorTemp.UART"
  }
}
```







### 24\.7 型号 Profile（S350L）



```JSON
{
  "description": "欧瑞博『集成空调 S350L』暖通一体机 Profile：UART(serverId=246) 接入，五端点；能力与功能码 1:1 对应。含能耗统计。",
  "profileId": "ORV.HVAC.S350L",
  "basedOn": "ORV.HVAC.INTEGRATED",
  "modelId": "200000088B",
  "manufacturer": "ORVIBO",
  "protocol": "uart",
  "nameI18n": "device.hvac.s350l",
  "overrides": {
    "ep1.AirConMode.values": [
      "cool",
      "heat",
      "fan",
      "dry",
      "quickHeat"
    ],
    "ep1.TargetTemp.range": {
      "min": 10,
      "max": 32
    },
    "ep1.TargetTemp.rangeByMode": {
      "dependsOn": "AirConMode",
      "ranges": {
        "cool": {
          "min": 16,
          "max": 32
        },
        "heat": {
          "min": 10,
          "max": 30
        },
        "quickHeat": {
          "min": 10,
          "max": 30
        }
      },
      "appliesWhen": [
        "cool",
        "heat",
        "quickHeat"
      ],
      "comment": "以产品手册为准：制冷 16~32℃、制热 10~30℃；功能码表 0x0C04 标注的 5~30℃ 为协议级范围，制冷上限按产品取 32℃。送风/除湿模式不支持温度设置。"
    },
    "ep2.TargetTemp.range": {
      "min": 10,
      "max": 30
    }
  },
  "defaults": {
    "ep1.Power": false,
    "ep1.AirConMode": "cool",
    "ep1.TargetTemp": 26,
    "ep1.AcFanAuto": true,
    "ep1.AcFanLevel": 50,
    "ep1.SwingUpDown": "off",
    "ep1.SwingLeftRight": "off",
    "ep1.Anion": false,
    "ep2.Power": false,
    "ep2.TargetTemp": 20,
    "ep3.Power": false,
    "ep3.FreshAirVolume": 50,
    "ep4.Power": false,
    "ep4.ZeroColdWater": false,
    "ep4.ZeroColdWaterDuration": 60,
    "ep4.ZeroColdWaterJog": false
  }
}
```



\\\> V180 Pro（`ORV.HVAC.V180PRO`，modelId `2000000891`）结构相同，仅多 `disabledCaps:["ep5.EnergyStat"]`。







### 24\.8 deviceCreate 实例化示例（节选 ep1 空调）



```JSON
{
  "deviceId": "DEV-HVAC-S350L-AC-001", "parentId": "GW-OFFICE-01",
  "profileId": "ORV.HVAC.S350L", "modelId": "200000088B",
  "manufacturer": "ORVIBO", "protocol": "uart", "endpoint": 1,
  "deviceType": "AirConditioner", "subDeviceType": "AirConditioner", "nameI18n": "device.hvac.ac",
  "capabilities": { "Power": false, "AirConMode": "cool", "TargetTemp": 26, "AcFanAuto": true, "AcFanLevel": 50, "SwingUpDown": "off", "Anion": false },
  "capMappings": {
    "Power":      { "path": "MAP.Power.UART.AC",     "capId": 16,  "attrId": "0x0C01" },
    "AirConMode": { "path": "MAP.AirConMode.UART",   "capId": 256, "attrId": "0x0C05" },
    "TargetTemp": { "path": "MAP.TargetTemp.UART.AC","capId": 257, "attrId": "0x0C04" },
    "AcFanAuto":  { "path": "MAP.AcFan.UART",        "capId": 264, "attrId": "0x0C02" },
    "AcFanLevel": { "path": "MAP.AcFan.UART",        "capId": 265, "attrId": "0x0C02" },
    "SwingUpDown":{ "path": "MAP.SwingUpDown.UART",  "capId": 266, "attrId": "0x0C08" },
    "Anion":      { "path": "MAP.Anion.UART",        "capId": 262, "attrId": "0x0332" }
  }
}
```







### 24\.9 报文转换逐字节示例（已含 CRC8 校验）







下行（OTSL → UART，设备地址 0x08）：



|OTSL 控制|功能码|完整串口帧|
|---|---|---|
|`{"Power":true}`|0C01|`a5 08 05 0f 00 00 17 00 00 00 f6 00 02 00 06 0c 01 00 02 00 01 7c`|
|`{"TargetTemp":26}`（制冷）|0C04=2600|`a5 08 05 0f 00 00 17 00 00 00 f6 00 02 00 06 0c 04 00 02 0a 28 cc`|
|`{"AirConMode":"quickHeat"}`|0C05=4|`a5 08 05 0f 00 00 17 00 00 00 f6 00 02 00 06 0c 05 00 02 00 04 e8`|
|`{"AcFanAuto":true}`|0C02=0（自动）|`a5 08 05 0f 00 00 17 00 00 00 f6 00 02 00 06 0c 02 00 02 00 00 dd`|
|`{"AcFanAuto":false,"AcFanLevel":60}`|0C02=160|`a5 08 05 0f 00 00 17 00 00 00 f6 00 02 00 06 0c 02 00 02 00 a0 b4`|
|`{"SwingUpDown":"pos3"}`|0C08=4|`a5 08 05 0f 00 00 17 00 00 00 f6 00 02 00 06 0c 08 00 02 00 04 1c`|

\|\`\{"Anion":true\}\`\|\*\***0332**\*\*\|\`a5 08 05 0f 00 00 17 00 00 00 f6 00 02 00 06 03 32 00 02 00 01 1c\`\|



上行（UART → OTSL，属性上报 cmdType=0x18）：



```Plain Text
帧：a5 08 05 13 00 00 18 00 00 00 f6 00 0c 0c 03 00 02 09 7e 0c 02 00 02 00 a0 31
解析：serviceId=000000f6  valueLen=0x000c=12
  [0c 03] len=2 data=[09 7e]=2430 → CurrentTemp=24.30℃（功能码 0C03, ÷100）
  [0c 02] len=2 data=[00 a0]=160  → 复合解码：AcFanAuto=false, AcFanLevel=160-100=60%
→ 上报 OTSL：{CurrentTemp:24.30, AcFanAuto:false, AcFanLevel:60}
```



\\\> 上表所有帧的末字节 CRC8（poly=0x07, init=0x00）均按算法生成并与 §2\.8 协议样例帧反向验证一致。负离子功能码为 \*\***0x0332**\*\*（非 0x0C32）。







### 24\.10 协议缺口（诚实标注）







下列产品宣传功能在修订后的 §2\.8 功能码表中\*\***无对应功能码**\*\*，因此不建模、不绑定（待功能码补充后回填，\*\***不臆造**\*\*）：



|产品功能|缺口|
|---|---|
|强劲除湿（V180 Pro）<br>|无功能码（旧版曾误用 0x0C33）|
|热水：出水温度/工作状态/工作模式/剩余加热时间/热水量|§2\.8 表仅含热水开关与零冷水（1801/1804/1805/180B），无上述功能码|
|新风：PM2\.5 / CO2 / 智能换新|§2\.8 表新风仅含 0C21/0C22/0C25|
|主机运行模式设置|§2\.8 仅含只读上报 0x043B，无可写主机模式|









---



**全链路物模型设计文档（完整版）结束**



后续建议：确认 Keys 能力的 Mapping 是否需要定义（当前为配置能力，无需运行时转换），若不需映射，可在 capMappings 中省略，或定义为一个空操作的默认 Mapping。

> (注：内容由 AI 生成，请谨慎参考）
