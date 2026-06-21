# OTSL物模型设备交互协议（系统内部）

## 一、物模型设置

1. 属性设置（设备控制）

接口说明：控制设备时桌面调用此接口向设备引擎控制设备，设备引擎返回控制结果。

**请求：  Launcher→DeviceEngine**

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|event|string|是|**om\.prop\.set**|
|serial|int|是|流水号，请求的唯一标识，全局唯一|
|data|object|是|数据结构见下表|

data的数据结构

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|deviceId|string|是|**设备ID**|
|**properties**|object|是|属性集<br>```Markdown<br>{<br>"属性名1":"值",<br>"属性名2":"值"<br>}<br>```|

**返回：    DeviceEngine→Launcher**

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|event|string|是|**om\.prop\.set**|
|serial|int|是|流水号，请求的唯一标识。要与请求的serial保持一致，全局唯一。|
|data|object|是|数据结构见下表|

data的数据结构

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|deviceId|string|是|设备ID|
|result|object|是|参考result数据结构描述|

result数据结构

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|errorCode|int|是|0： 设置成功<br>\>0: 设置失败|
|capabilities|object|是|如果控制失败，则返回此设备当前的所有属性状态|

## 二、物模型上报

### 1\.属性上报

**返回： ** DeviceEngine\-\>Launcher

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|event|string|是|**om\.prop\.upload**|
|serial|int|是|流水号，请求的唯一标识|
|data|struct|是|设备对象\+属性状态|



## 三、物模型设备列表获取/上报

**1\.1 请求： ** Launcher→DeviceEngine

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|event|string|是|**om\.device\_list\.get**|
|serial|int|是|流水号，请求的唯一标识|
|data|object|否|数据结构见下表|

data的数据结构

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|deviceList|array|否|数组支持deviceId\(string型\)获取，数组为空默认获取全部，例："device": \["deviceId1", "deviceId2"\]|

**1\.2  返回： ** DeviceEngine\-\>Launcher

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|event|string|是|**om\.device\_list\.get**|
|serial|int|是|流水号，请求的唯一标识|
|data|object|是|数据结构见下表|

data的数据结构

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|errorCode|int|是|0：处理成功<br>\>0：处理失败|
|isAllDevices|bool|是|是否返回所有设备默认 true|
|deviceList|array|是|数组元素结构见 **device数据结构**|

device数据结构：设备对象\+设备属性

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|deviceId|string|是||
|properties|object|是|```Markdown<br>{<br>"属性名1":"值",<br>"属性名2":"值"<br>}<br>```|

**1\.3  上报： ** DeviceEngine\-\>Launcher

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|event|string|是|**om\.device\_list\.upload**|
|serial|int|是|流水号，请求的唯一标识|
|data|object|是|数据结构见下表|

|名称|**类型**|必填|**说明**|
|---|---|---|---|
|deviceList|array|是|**详情见 1\.2章的deviceList定义**|

## 四、物模型配置交互接口

本节定义 Launcher 与 DeviceEngine 之间的 OTSL 配置元数据交互接口。全局能力、品类模板、型号/Profile 实例化配置分别通过 om\.capability\.\*、om\.template\.\*、om\.profile\.\* 获取或上报；指定设备实例展开后的有效能力仍通过 om\.device\_capability\.\* 获取。

### 1\. 接口总览

|事件|方向|说明|
|---|---|---|
|om\.capability\.get|Launcher \-\> DeviceEngine|获取全部或指定 pid 的全局能力元定义。|
|om\.capability\.upload|DeviceEngine \-\> Launcher|主动上报全局能力元定义的全量或增量变化。|
|om\.template\.get|Launcher \-\> DeviceEngine|获取全部或指定条件的品类模板。|
|om\.template\.upload|DeviceEngine \-\> Launcher|主动上报品类模板的全量或增量变化。|
|om\.profile\.get|Launcher \-\> DeviceEngine|获取全部或指定条件的型号/Profile 实例化配置。|
|om\.profile\.upload|DeviceEngine \-\> Launcher|主动上报型号/Profile 实例化配置的全量或增量变化。|

- 所有接口外层字段统一为 event、serial、data。

- 返回接口的处理结果统一放在 data\.errorCode；0 表示成功，\>0 表示失败。

- 请求数组为空或省略时，默认获取全部。

- payload 不携带 msgType，事件名即接口语义。

### 2\. 全局能力元定义：om\.capability\.get / om\.capability\.upload

**2\.1 请求：** Launcher \-\> DeviceEngine

|名称|类型|必填|说明|
|---|---|---|---|
|event|string|是|固定为 om\.capability\.get。|
|serial|int|是|流水号，请求的唯一标识。|
|data|object|否|数据结构见下表；省略表示获取全部能力。|

data 数据结构

|名称|类型|必填|说明|
|---|---|---|---|
|pids|array|否|按 pid 获取指定能力；省略或空数组表示获取全部能力。|

**2\.2 返回：** DeviceEngine \-\> Launcher

|名称|类型|必填|说明|
|---|---|---|---|
|event|string|是|固定为 om\.capability\.get。|
|serial|int|是|与请求 serial 保持一致。|
|data|object|是|数据结构见下表。|

data 数据结构

|名称|类型|必填|说明|
|---|---|---|---|
|errorCode|int|是|0：处理成功；\>0：处理失败。|
|isAllCapability|bool|是|是否返回全部能力|
|capabilityList|array|否|数组元素结构见 OtslCapabilityDefinition。|

**2\.3 主动上报：** DeviceEngine \-\> Launcher

|名称|类型|必填|说明|
|---|---|---|---|
|event|string|是|固定为 om\.capability\.upload。|
|serial|int|是|DeviceEngine 生成的流水号。|
|data|object|是|数据结构见下表。|

data 数据结构

|名称|类型|必填|说明|
|---|---|---|---|
|reportType|string|是|full 表示全量上报；delta 表示增量上报。|
|capabilityList|array|否|新增或更新的能力元定义，数组元素结构见 OtslCapabilityDefinition。|

### 3\. 品类模板：om\.template\.get / om\.template\.upload

**3\.1 请求：** Launcher \-\> DeviceEngine

|名称|类型|必填|说明|
|---|---|---|---|
|event|string|是|固定为 om\.template\.get。|
|serial|int|是|流水号，请求的唯一标识。|
|data|object|否|数据结构见下表；省略表示获取全部模板。|

data 数据结构

|名称|类型|必填|说明|
|---|---|---|---|
|isAllTemplates|bool|是|是否返回全部模板。|
|templateIds|array|否|按模板 ID 获取；省略或空数组表示获取全部模板。<br>isAllTemplates为true时，此字段无需处理<br>isAllTemplates为false时，且deviceTypes为空是有效果。|
|deviceTypes|array|否|按设备类型过滤，例如 Light、Switch、Curtain。<br>isAllTemplates为true时，此字段无需处理<br>isAllTemplates为false时，且templateIds为空是有效。|

**3\.2 返回：** DeviceEngine \-\> Launcher

|名称|类型|必填|说明|
|---|---|---|---|
|event|string|是|固定为 om\.template\.get。|
|serial|int|是|与请求 serial 保持一致。|
|data|object|是|数据结构见下表。|

data 数据结构

|名称|类型|必填|说明|
|---|---|---|---|
|errorCode|int|是|0：处理成功；\>0：处理失败。|
|isAllTemplates|bool|是|是否返回全部模板。|
|templateList|array|否|数组元素结构见 OtslTemplate。|

**3\.3 主动上报：** DeviceEngine \-\> Launcher

|名称|类型|必填|说明|
|---|---|---|---|
|event|string|是|固定为 om\.template\.upload。|
|serial|int|是|DeviceEngine 生成的流水号。|
|data|object|是|数据结构见下表。|

data 数据结构

|名称|类型|必填|说明|
|---|---|---|---|
|reportType|string|是|full 表示全量上报；delta 表示增量上报。|
|templateList|array|否|新增或更新的品类模板，数组元素结构见 OtslTemplate。|
|deletedTemplateIds|array|否|删除的模板 ID。|

### 4\. 型号/Profile 实例化配置：om\.profile\.get / om\.profile\.upload

**4\.1 请求：** Launcher \-\> DeviceEngine

|名称|类型|必填|说明|
|---|---|---|---|
|event|string|是|固定为 om\.profile\.get。|
|serial|int|是|流水号，请求的唯一标识。|
|data|object|否|数据结构见下表；省略表示获取全部 Profile。|

data 数据结构

|名称|类型|必填|说明|
|---|---|---|---|
|profileIds|array|否|按 Profile ID 获取；省略或空数组表示获取全部 Profile。|

**4\.2 返回：** DeviceEngine \-\> Launcher

|名称|类型|必填|说明|
|---|---|---|---|
|event|string|是|固定为 om\.profile\.get。|
|serial|int|是|与请求 serial 保持一致。|
|data|object|是|数据结构见下表。|

data 数据结构

|名称|类型|必填|说明|
|---|---|---|---|
|errorCode|int|是|0：处理成功；\>0：处理失败。|
|isAllProfiles|bool|是|是否返回全部 Profile。|
|profileList|array|否|数组元素结构见 OtslProfile。|
|missingProfileIds|array|否|请求中 DeviceEngine 未找到的 Profile ID。|

**4\.3 主动上报：** DeviceEngine \-\> Launcher

|名称|类型|必填|说明|
|---|---|---|---|
|event|string|是|固定为 om\.profile\.upload。|
|serial|int|是|DeviceEngine 生成的流水号。|
|data|object|是|数据结构见下表。|

data 数据结构

|名称|类型|必填|说明|
|---|---|---|---|
|reportType|string|是|full 表示全量上报；delta 表示增量上报。|
|profileList|array|否|新增或更新的 Profile 实例化配置，数组元素结构见 OtslProfile。|
|deletedProfileIds|array|否|删除的 Profile ID。|

### 5\. 配置结构字段

**5\.1 OtslCapability**

|字段|类型|必填|说明|
|---|---|---|---|
|pid|string|是|能力标识，UpperCamelCase。|
|type|string|是|property、command、event、composite。|
|access|string|否|属性访问权限，例如 r、rw；command 和 event 可省略。|
|dataType|string|是|bool、uint8、uint16、int8、float、enum、struct、array、bitmap 等。|
|range|object|否|数值范围，例如 min/max。|
|step|number|否|数值步进。|
|unit|string|否|单位。|
|values|array|否|枚举值。|
|fields|object|否|struct 字段定义。|
|itemSchema|object/string|否|array 元素定义。|
|default|any|否|默认值。|
|system|bool|否|是否系统能力，例如 FindDevice、Online。|
|sceneSupported|bool|否|是否支持场景。|
|scheduleSupported|bool|否|是否支持日程。|
|descI18n|string|否|多语言描述 key。|
|version|int|否|能力定义版本。|
|updateTime|number|否|更新时间，毫秒时间戳。|

**5\.2 OtslTemplate**

|字段|类型|必填|说明|
|---|---|---|---|
|templateId|string|是|品类模板 ID，例如 ORV\.LIGHT\.CCT。|
|deviceType|string|是|设备类型，对应 OTSL category。|
|subDeviceType|string|是|子设备类型，对应 OTSL subCategory。|
|name|string|否|模板名称。|
|description|string|否|模板说明。|
|pids|array|是|模板基础能力集合。|
|defaults|object|否|模板默认值，key 为 pid。|
|capMappings|object|否|显式 Mapping 元数据，只解析和校验，不执行 MappingPool fallback 或协议转换。|
|version|int|否|模板版本。|
|updateTime|number|否|更新时间，毫秒时间戳。|

**5\.3 OtslProfile**

|字段|类型|必填|说明|
|---|---|---|---|
|profileId|string|是|Profile ID，设备列表中的 profileId 必须能解析到该值。|
|templateId|string|是|所属模板 ID；等同 OTSL Profile 中 basedOn 的解析结果。|
|protocol|string|是|协议类型，例如 zigbee。|
|deviceType|string|是|设备类型。|
|subDeviceType|string|是|子设备类型。|
|profileName|string|否|Profile 名称。|
|defaults|object|否|型号默认值，key 为 pid。|
|overrides|object|否|型号覆盖项，key 为 pid，value 为被覆盖的 Capability 元数据片段。|
|disabledPids|array|否|在该型号中禁用的能力。|
|capMappings|object|否|显式 Mapping 元数据，只解析和校验。|
|version|int|否|Profile 版本。|
|updateTime|number|否|更新时间，毫秒时间戳。|

注意：上述配置接口不返回 capId、endpoint、ZCL 或厂商协议转换细节；capMappings 仅作为显式 Mapping 元数据，由桌面解析和校验，不作为桌面运行时协议转换路径。



> (注：内容由 AI 生成，请谨慎参考）
