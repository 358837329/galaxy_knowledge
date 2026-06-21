# http和mqtt接口设计方案v2



lgs获取动态配置地址:https://lgs\.orvibo\.com/getHost

# 一、MQTTS通用规范

## 2\.1 MQTT 



MQTT 是一个基于客户端\-服务器的简单的消息传递协议，支持 QoS，设计轻量且省带宽，与数据无关（不关心 Payload 数据格式），支持持续地会话感知能力，设计用于具有低带宽的受限设备。

设备可作为客户端的形式通过 MQTT 协议来发布和订阅消息，从而实现设备的数据上报和实时控制。



### MQTT 的支持情况

- 支持MQTT的PUB、SUB、PING、PONG、CONNECT、DISCONNECT和UNSUB等报文。

- 支持clean session。

- 支持QoS 0、QoS 1，QoS 2。

- 不支持SUB QoS，消息QoS以发送方（PUB）指定为准。

- MQTT 版本主要有三个，分别是 MQTT 3\.1、MQTT 3\.1\.1 和 MQshuTT 5。目前，物联网环境中使用最多的是 MQTT 3\.1\.1 协议。

最高Qos级别确认？目前涂鸦，阿里等平台都只到QoS1

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=M2I5Yjg2MjMxMDdmNjJkMTJkOTJjMDMxODBhNGQyN2NfYzU0ODUyZDQwZmY0NTc0YjkxM2E1ZDIyODA1MDNhZDlfSUQ6NzYzNzQ0MTYxNjYzODMxNTQ5NF8xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)







### MQTT 接入点

平台支持全球多个区域的设备接入，通过lgs获取对应的接入点。

全球3 大区 MQTT 接入点如下：

### MQTT链接证书（X\.509 证书认证）

采用tls双向认证

客户端证书：x\.509证书

CA正式：

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MzdhZmRiNjJmOTNlOWE0NDcyOTQ4MjE3Njg1YjVkMDJfODhhODA5MzhhZjAyMWY2ZDcxMjhkMDA4OGM3NTBlYjhfSUQ6NzYzNzQ0MDY1MzI2MjE0NjUxNF8xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)





### MQTT 保活

MQTT 保活或者 MQTT 心跳是指设备在一个心跳周期内向云端发送保活报文，云端依据此报文判断设备是否在线。

保活时间建议是 60 秒，不建议低于此值。从设备端发起的 `CONNECT` 报文开始计时，在收到 PING 消息时云端重置计时器。在超过 1\.5 个心跳周期，云平台未收到消息，云平台会断开连接，设备此时是离线状态。

例如：设备设置的心跳周期是 60s，当设备断网 90s（60 × 1\.5 = 90s）左右时，能观察到设备在云端是离线状态。



- 请求与响应模式

MQTT协议采用发布与订阅模式，通过异步消息传输，实现发布者和订阅者完全解耦。在物联网设备的实际业务场景下，可使用请求与响应模式，解决需要回复的场景需求。例如服务端控制设备开关、设备请求服务端数据等场景。通过requestId关联

```mermaid
sequenceDiagram
    autonumber
    participant Device as 设备
    participant Broker as MQTT Broker
    participant Server as 业务服务端

    Note over Device, Server: 1. 建立连接与订阅
    Device->>Broker: SUBSCRIBE (Topic: cmd/device_123/req)
    Server->>Broker: SUBSCRIBE (Topic: resp/server_001)
    
    Note over Device, Server: 2. 场景一：服务端控制设备开关 (同步转异步)
    Server->>Broker: PUBLISH (Topic: cmd/device_123/req)<br/>Payload: {"cmd":"switch", "value":"on"}<br/>Property: ResponseTopic=resp/server_001<br/>Property: requestId=MsgID_1001
    activate Server
    
    Broker-->>Device: 转发请求消息
    Note right of Device: 设备执行开关操作...
    
    Device->>Broker: PUBLISH (Topic: resp/server_001)<br/>Payload: {"status":"success"}<br/>Property: requestId=MsgID_1001
    
    Broker-->>Server: 转发响应消息
    deactivate Server
    Note right of Server: 匹配requestId=MsgID_1001<br/>确认指令执行成功

    Note over Device, Server: 3. 场景二：设备主动请求服务端数据
    Device->>Broker: PUBLISH (Topic: req/device_123/data)<br/>Payload: {"type":"config"}<br/>Property: ResponseTopic=resp/device_123<br/>Property: requestId=MsgID_2005
    
    Broker-->>Server: 转发请求消息
    Note left of Server: 服务端查询数据库...
    
    Server->>Broker: PUBLISH (Topic: resp/device_123)<br/>Payload: {"config":"{...}"}<br/>Property: requestId=MsgID_2005
    
    Broker-->>Device: 转发响应消息
    Note right of Device: 设备根据ID匹配请求<br/>更新本地配置


```





- MQTT、认证中心、设备/客户端架构图

```mermaid
sequenceDiagram
    participant Device as 设备/客户端
    participant AuthSrv as 认证中心
    participant MQTT as MQTT Broker
    
    Note over Device, AuthSrv: 阶段一：获取令牌 (HTTPS)
    Device->>AuthSrv: POST /iot-auth/api/deviceAccessToken(设备ID, 密钥/签名)
    AuthSrv-->>Device: 返回 JWT Token (有效期 7~10天)
    
    Note over Device, MQTT: 阶段二：MQTT连接 (MQTT over TLS)
    Device->>MQTT: ClientID, Username="username", Password=<Token>
    MQTT->>MQTT: 验证签名、有效期、Payload权限
    MQTT-->>Device: CONNACK (连接成功)
    
    Note over Device, MQTT: 阶段三：通信
    Device->>MQTT: Publish/Subscribe (依据Payload权限)

```





## 2\.2 认证TLS \+ JWT 认证方案

该方案采用双向解耦设计：设备认证与MQTT连接分离。

1. 认证阶段：设备通过HTTPS协议访问认证中心，获取短期有效的JWT Token。

2. 连接阶段：设备使用TLS加密连接MQTT Broker，在CONNECT报文中携带JWT作为凭证。





### 认证接口：获取MQTT连接令牌

此接口由业务认证中心提供，供设备调用。

- 接口路径：`POST /iot-auth/v2/api/deviceAccessToken`

- 协议： POST

- Content\-Type：`application/json`

#### 请求参数

#### 请求示例

```JSON
{
    "clientid": "device_10086_client",
    "username": "550e8400-e29b-41d4-a716-446655440000",
    "password": "e8b5c5a9d1f7e2b8a3c4d5e6f7a8b9c0",
    "random": "a1b2c3d4",
    "timestamp": 1716350000000,
    "sign": "f7a8b9c0d1e2b3c4a5b6c7d8e9f0a1b2"
}

```

#### 响应参数

#### 响应示例

```JSON
{
    "code": 0,
    "msg": "success",
    "data":
    {
        "accessToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "expireTime": 1715987200000
    }
}
```







### mqtt连接

沪

测试链接：  [homemate\-test\.orvibo\.com](http://homemate-test.orvibo.com) 8883

|参数名|类型|说明|是否必填|
|---|---|---|---|
|client\_id|String<br>|client\_id每个设备唯一，uid\_mac组成|是|
|username|String|设备uid|是|
|password|String|accessToken|是|



![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZWQ2ZDBhMGRhMjI1NmRkZTBmN2M4NDZjMmVjM2VhMmJfZDgxNDE5NzVjYWQzMDFiM2Q4NGNkNzZjMGIxNjkzYjRfSUQ6NzYzNzM5Njc2MTcyMzY2OTQ3N18xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)



## 2\.3 通用请求和响应返回



通用请求：

|参数名|类型|说明|是否必填|
|---|---|---|---|
|requestId<br>|String<br>|唯一流水号，每个消息requestId在当前设备中具有唯一性，取毫秒级时间戳\+（1\~9999）四位随机，例如1773047310066，再追加2344，则为17730473100662344，<br>如果随机数据1，则17730473100660001，|是|
|time|long|时间戳|是|
|sys\.ack|int|请求参数 ack=1,则需要回复结构，ack=0步需要回复。默认1|否|
|requestId|String|唯一流水号|是|
|data|Json|具体数据|是|



通用数据结构提

```JSON
{
  "requestId": "66666686868",//请求标识
  "time": 1780104846459,//时间戳
  "sys":{
        "ack": 1 //请求参数 ack=1,则需要回复结构，ack=0不需要回复
   },
  "data":{}//对应接口数据
}
```





通用返回：

```JSON
{
  "requestId": "66666686868",
  "code":0，
  "msg":"",
  "data":{
  }
}
```

|参数名|类型|说明|是否必填|
|---|---|---|---|
|code|Int|结果码。返回0表示成功，返回其他状态码，表示失败。|是|
|msg|String|结果信息|否|
|requestId|String|唯一流水号|是|
|data|Json|接口其他数据返回|否|

## 2\.4 通用code



## 2\.5 设备拓扑关系管理



### 

### 添加设备

数据上行。

- 请求Topic：`/sys/${modelId}/${UID}/thing/topo/add`

- 响应Topic：`/sys/${modelId}/${UID}/thing/topo/add_reply`

网关类型的设备，可以通过该Topic上行请求添加它和子设备之间的拓扑关系，返回成功添 加拓扑关系的子设备。

#### 交互流程

```mermaid
sequenceDiagram
  participant 网关设备
  participant 子设备
  participant MQTT-Server
  participant 业务系统

  alt 发现子设备
  网关设备->>子设备: 网关发现本地子设备
  子设备-->>网关设备: 返回子设备信息
  end

 
  网关设备->>MQTT-Server: 发送添加设备消息 /sys/${modelId}/${UID}/thing/topo/add
  MQTT-Server->>业务系统: 添加子设备
  业务系统->>业务系统: 建立设备拓扑关系

  alt 当设备上报显示设置ack标识则响应回复
  业务系统-->>MQTT-Server: 回复响应
  MQTT-Server-->>网关设备: 响应上报处理结果/sys/${modelId}/${UID}/thing/topo/add_reply
  end```



#### 设备发送消息

**Topic：**`/sys/${modelId}/${UID}/thing/topo/add`

```JSON
{
    "requestId": "45lkj355123****",
    "time": 1626197189600,
    "version": "1.0",
    "data":
    [
        {
            
            "extAddr": "107060432425",
            "modelId": "2400000845",
            "version": "0.4.10",
            "shortAddr":"xxxx",
            "versionList":[
                {
                "type":1,
                 "version":"0.4.10"
                }
            ],
            "sign":"adstewq35324ds****",
        },
        {
            "extAddr": "1070604324225",
            "modelId": "2400000845",
            "version": "0.4.10",
            "sign":"adstewq35324ds****",
            "versionList":[
                {
                "type":1,
                 "version":"0.4.10"
                }
            ],
        }
    ]
}
```

**参数说明**



#### 设备接收消息

**Topic：****`/sys/${modelId}/${UID}/thing/topo/add`****\_reply**

```JSON
{
    "requestId": "45lkj355123****",
    "time": 1626197189640,
    "version": "1.0",
    "code": 0,
    "data":
    [
        {
            "deviceId": "DEV-SW-3K-PANEL-001",
            "parentId": "GW-OFFICE-01",
            "mac": "000dxxxx",
            "profileId": "ORV.SW.C1.3K",
            "modelId": "cd2615bafa7d405585f816365c23bbd2",
            "company": "ORVIBO",
            "protocol": "zigbee",
            "endpoint": 1,
            "subCategory": "KeyPanel",
            "capMappings":
            {
                "Keys": "MAP.Keys.ZB.Std"
            }
        },
        {
            "deviceId": "DEV-SW-3K-RELAY1-002",
            "parentId": "GW-OFFICE-01",
            "mac": "000dxxxxxxx",
            "profileId": "ORV.SW.C1.3K",
            "modelId": "cd2615bafa7d405585f816365c23bbd2",
            "company": "ORVIBO",
            "protocol": "zigbee",
            "endpoint": 2,
            "subCategory": "Light",
            "nameI18n": "device.relay.n1",
            "capMappings":
            {
                "Power": "MAP.Power.ZB.Std",
                "PowerOnState": "MAP.PowerOnState.ZB.Std"
            }
        }
    ]
}
```





**参数说明**





### 删除设备



#### 交互流程



网关请求云端删除与指定子设备的拓扑关系，云端返回请求结果。该请求不会删除子设备。删除拓扑关系后，子设备还能和该网关或其它网关再次建立拓扑关系。

数据上行。

- 请求Topic：`/sys/${modelId}/${UID}/thing/topo/delete`

- 响应Topic：`/sys/${modelId}/${UID}/thing/topo/delete_reply`

网关类型的设备，可以通过该Topic上行请求删除它和子设备之间的拓扑关系，返回成功删除拓扑关系的子设备。



```mermaid
sequenceDiagram
  participant 网关设备

  participant MQTT-Server
  participant 业务系统


  网关设备->>MQTT-Server: 发送删除设备消息 /sys/${modelId}/${UID}/thing/topo/delete
  MQTT-Server->>业务系统: 收到删除设备消息
  业务系统->>业务系统: 删除网关和指定设备拓扑关系

  alt 当设备上报显示设置ack标识则响应回复
  业务系统-->>MQTT-Server: 回复响应
  MQTT-Server-->>网关设备: 响应上报处理结果/sys/${modelId}/${UID}/thing/topo/delete_reply
  end```

#### 设备发送消息

**Topic：**`sys/${modelId}/${UID}/thing/topo/delete`

```JSON
{
    "requestId":"45lkj355123****",
    "time":1626197189600,
    "version":"1.0",
   //删除的设备唯一id列表
    "data":[
        
         "w-1ee2b327652249a7bf4df2343861f39a",
         "w-1ee2b327652249a7bf4df2343861f39b"
       
    ]
}

```



**参数说明**



#### 设备接收消息

**Topic：****`sys/${modelId}/${UID}/thing/topo/delete`****\_reply**



```JSON
{
    "requestId":"45lkj355123****",
    "time":1626197189640,
    "version":"1.0",
    "code":0,
        "data":[
      "devId123455as****",
      "devId123456ty****"
    ]
}

```

**参数说明**



### app删除设备



#### 交互流程



网关请求云端删除与指定子设备的拓扑关系，云端返回请求结果。该请求不会删除子设备。删除拓扑关系后，子设备还能和该网关或其它网关再次建立拓扑关系。

数据上行。

- 接收Topic：`/sys/${modelId}/${UID}/thing/topo/appdelete`

- 响应Topic：`/sys/${modelId}/${UID}/thing/topo/appdelete_reply`

网关类型的设备，可以通过该Topic上行请求删除它和子设备之间的拓扑关系，返回成功删除拓扑关系的子设备。



```mermaid
sequenceDiagram
  participant 网关设备

  participant MQTT-Server
  participant 业务系统


  网关设备->>MQTT-Server: 发送删除设备消息 /sys/${modelId}/${UID}/thing/topo/delete
  MQTT-Server->>业务系统: 收到删除设备消息
  业务系统->>业务系统: 删除网关和指定设备拓扑关系

  alt 当设备上报显示设置ack标识则响应回复
  业务系统-->>MQTT-Server: 回复响应
  MQTT-Server-->>网关设备: 响应上报处理结果/sys/${modelId}/${UID}/thing/topo/delete_reply
  end```

#### 设备接收消息

**Topic：****`/`**`sys/${modelId}/${UID}/thing/topo/appdelete`

```JSON
{
    "requestId":"45lkj355123****",
    "time":1626197189600,
    "version":"1.0",
   //删除的设备唯一id列表
    "data":[
     "w-1ee2b327652249a7bf4df2343861f39a",
     "w-1ee2b327652249a7bf4df2343861f39b"
    ]
}

```



**参数说明**



#### 设备发送消息

**Topic：****`/sys/${modelId}/${UID}/thing/topo/appdelete`****\_reply**



```JSON
{
    "requestId":"45lkj355123****",
    "time":1626197189640,
    "version":"1.0",
    "code":0,
        "data":[
      "devId123455as****",
      "devId123456ty****"
    ]
}

```

**参数说明**



### 通知拓扑关系变更

云端变更拓扑关系，如往拓扑关系中新增子设备，或把子设备从拓扑关系中删除，发送消息通知网关。

#### 交互流程

```mermaid
sequenceDiagram
  
  participant 业务系统
  participant MQTT-Server
  participant 网关设备

  业务系统-->>MQTT-Server: 网关拓扑禁止、解除禁用或删除子设备

  MQTT-Server->>网关设备: 通知拓扑关系变更/sys/{modelId}/${uid}/thing/topo/change
  
  ```



#### 设备接收消息

**Topic：/sys/\{modelId\}/$\{uid\}/thing/topo/change**

```JSON
{
    "requestId": "45lkj355123****",
    "time": 1626197189600,
    "data":
    [
        {
           
            "deviceId": "a1hRrzD****",
            "deviceName": "abcd",
            "status": 0
        }
    ]
}
```

**参数说明**

#### 设备发送消息

**Topic：/sys/\{modelId\}/$\{uid\}/thing/topo/change\_reply**

```JSON
{
    "requestId": "123",
    "code": 0,
    "data":
    {}
}
```







### 子设备上线

子设备的上下线需要网关代理上报。

网关可逐个或批量上报子设备的在线状态。在上报子设备在线状态之前，需要建立网关和子设备的拓扑关系。网关上报子设备在线状态时，云端会校验网关和子设备的拓扑关系，并进行身份验证，确定网关是否有权代理子设备上下线。

#### 交互流程

```mermaid
sequenceDiagram
  participant 子设备
  participant 网关设备
  participant MQTT-Server
  participant 业务系统

  网关设备-->>子设备: 探测子设备是否在线
  子设备-->>网关设备: 子设备离线
  网关设备-->>MQTT-Server: 上报子设备上线消息/sys/${modelId}/${uid}/thing/sub/offline
  MQTT-Server->>业务系统: 透传消息
  业务系统->>业务系统: 更新设备状态
  
```

#### 设备发送消息

**topic：/sys/$\{modelId\}/$\{uid\}/thing/sub/online**

```JSON

{
    "requestId":"45lkj3551234001",
    "time":1626197189600,
    "data":[
      "123455asdf",
      "123456tyiy"
    ]
}

```





**参数说明**



#### 

### 子设备下线



#### 交互流程

```mermaid
sequenceDiagram
  participant 子设备
  participant 网关设备
  participant MQTT-Server
  participant 业务系统

  网关设备-->>子设备: 探测子设备是否离线
  子设备-->>网关设备: 子设备离线
  网关设备-->>MQTT-Server: 上报子设备上线消息/sys/${modelId}/${uid}/thing/sub/offline
  MQTT-Server->>业务系统: 透传消息
  业务系统->>业务系统: 更新设备状态
  ```

#### 设备发送消息

**topic：/sys/$\{modelId\}/$\{uid\}/thing/sub/offline**

```JSON

{
    "requestId":"45lkj3551234001",
    "time":1626197189600,
    "data":[
      "123455asdf",
      "123456tyiy"
    ]
}

```



**参数说明**



### 设备变化消息通知

云端变更拓扑关系，如往拓扑关系中新增子设备，或把子设备从拓扑关系中删除，发送消息通知网关。

#### 交互流程

```mermaid
sequenceDiagram
  
  participant 业务系统
  participant MQTT-Server
  participant 网关设备

  业务系统-->>MQTT-Server: 发送消息通知

  MQTT-Server->>网关设备: 通知/sys/{modelId}/${uid}/thing/topo/change
  
  ```



#### 设备接收消息

**Topic：/sys/\{modelId\}/$\{uid\}/thing/topo/change**

```JSON
{
    "requestId": "45lkj355123****",
    "time": 1626197189600,
    "data":
    {   
        "msgType":"",
        "msgData":{

        } 
    }
}
```

**参数说明**



msgType







#### 设备发送消息

**Topic：/sys/\{modelId\}/$\{uid\}/thing/topo/change\_reply**

```JSON
{
    "requestId": "123",
    "code": 0,
    "data":
    {}
}
```







## 2\.6 设备属性、事件、服务

\[1081\.class\]

\[1029\.class\]

\[1027\.class\]

\[1026\.class\]

\[1025\.class\]



---

### 属性上报



#### 交互流程



```mermaid
sequenceDiagram
  设备->> 设备: 设备属性发生变化
  设备->>云端(mqtt): 发送属性上报消息/sys/${modelId}/${UID}/thing/property/shadow/post
  云端(mqtt)->>业务系统: 存储属性最新值
  alt 当设备上报显示设置ack标识则响应回复
  业务系统-->>云端(mqtt): 回复响应
  云端(mqtt)-->>设备: 响应上报处理结果/sys/${modelId}/${UID}/thing/property/shadow/post_reply
  end```



#### 设备发送消息

设备主动向云端上报设备属性值。

**Topic：/sys/$\{modelId\}/$\{UID\}/thing/property/shadow/post**

```JSON
{
    "requestId": "45lkj3551234***",
    "time": 1626197189638,
    "dataVer":1
    "sys":
    {
        "ack": 0
    },
    "data":
    {    
        "deviceId":"xxx",
        "properties":{
            "color":"green", 
            "brightness":50
        },
        "online":1
    }
}
```



**参数说明**



#### 设备接收消息

云端处理上报后，默认不对属性上报消息进行响应，除非设备端在上报时显式指定 `ack` 为 `1`。

**Topic：**/sys/$\{modelId\}/$\{UID\}/thing/property/shadow/post\_reply



```JSON
{
        "requestId":"45lkj3551234***",
        "time":1626197189640,
        "code":0
}

```

**参数说明**



**状态码说明**



#### 设备接收有显示权限的设备状态

**Topic：**/sys/\{modelId\}/\{uid\}/**thing/property/deviceAuthority/shadow/post**



```JSON
{
    "requestId": "45lkj3551234***",
    "time": 1626197189638,
    "dataVer":1
    "sys":
    {
        "ack": 0
    },
    "data":
    {    
        "deviceId":"xxx",
        "properties":{
            "color":"green", 
            "brightness":50
        },
        "online":1
    }
}
```



#### APP接收消息



**Topic：**/app/family/\{familyId\}/**thing/property/shadow/post**



```JSON
{
    "requestId": "45lkj3551234***",
    "time": 1626197189638,
    "dataVer":1
    "sys":
    {
        "ack": 0
    },
    "data":
    {    
        "deviceId":"xxx",
        "properties":{
            "color":"green", 
            "brightness":50
        },
        "online":1
    }
}
```

**参数说明**



---

### 属性设置

#### 交互流程

```mermaid
sequenceDiagram

  业务系统->>云端: 设置设备属性

  云端->> 设备: 发送属性设置消息/sys/${modelId}/${UID}/thing/property/shadow/set
  设备->>设备: 执行属性变更

  alt 当上报显示设置ack标识则响应回复
  设备-->>云端: 回复响应响应上报处理结果/sys/${modelId}/${UID}/thing/property/shadow/set_reply
  end```



#### 设备接收消息

设备接收云端发送的属性设置消息。

**Topic：/sys/\{modelId\}/$\{uid\}/thing/property/shadow/set**

```JSON
{
        "requstId":"45lkj3551234***",
        "time":1626197189638,
        "data":{
            "deviceId":"xxxx",
            "properties":
            {
                "color":"green", 
                "brightness":50
            },
            "commands":{
                "CurtainAction":"0"
            }
        }
}

```



**参数说明**





#### 设备发送消息

设备在处理属性设置之后，默认不对属性设置消息进行响应，除非云端在设置消息中显式指定 `ack` 为 `1`。

**Topic：/sys/\{modelId\}/$\{uid\}/thing/property/shadow/set\_reply**

```JSON
{
    "requestId": "45lkj3551234***",
    "time": 1626197189640,
    "code": 0
}

```



**参数说明**

---

### 事件上报



#### 交互流程



```mermaid
sequenceDiagram
  设备->> 设备: 设备本地发生事件
  设备->>云端(mqtt): 发送事件触发消息 /sys/${modelId}/${UID}/thing/event/trigger
  云端(mqtt)->>业务系统: 通知设备事件发生

  alt 当设备上报显示设置ack标识则响应回复
  业务系统-->>云端(mqtt): 回复事件响应
  云端(mqtt)-->>设备: 响应事件处理结果/sys/${modelId}/${UID}/thing/event/trigger_reply
  end```



#### 设备发送消息

设备主动向云端上报设备事件触发的消息。

**Topic：/sys/$\{modelId\}/$\{UID\}/thing/event/trigger**

```JSON
{
    "requestId": "45lkj3551234***",
    "time": 1626197189638,
    "data":
    {
        "deviceId":"xxxx",
        "eventCode": "testEvent",
        "eventTime": 1626197189630,
        "outputParams":
        {
            "outputParam1": "value1",
            "outputParam2": "value2"
        }
    }
}
```

**参数说明**

**不同事件触发参数细节**

|eventCode|eventCode描述|outputParams|outputParams输入参数描述|
|---|---|---|---|
|SCENE\_TRIGGER<br>|情景触发<br>|\{<br>  <br>\}|sceneId：情景ID<br>|
|REMOTE\_KEY\_TRIGGER|按键触发|\{<br><br>\}|bindId : 绑定id|





#### 设备接收消息

云端接收事件消息之后，默认不对消息进行响应，除非设备在上报消息中显式指定 `ack` 为 `1`。

**Topic：/sys/$\{modelId\}/$\{UID\}/thing/event/trigger\_reply**

```JSON

{
        "requestId":"45lkj3551234***",
        "time":1626197189640,
        "code":0
}

```

**参数说明**

**状态码说明**



---



### 服务/动作执行



#### 交互流程



```mermaid
sequenceDiagram

  业务系统->>云端: 执行设备动作

  云端->> 设备: 发送动作执行消息/sys/{modelId}/${uid}/thing/service/execute
  设备->>设备: 执行动作指命

  alt 当上报显示设置ack标识则响应回复
  设备-->>云端: 回复响应响应上报处理结果/sys/{modelId}/${uid}/thing/service/execute_reply
  云端->>业务系统: 业务逻辑处理
  end```



#### 设备接收消息

设备接收云端发送的动作执行消息。

**Topic：/sys/\{modelId\}/$\{uid\}/thing/service/execute**

```JSON
{
    "requestId": "45lkj3551234***",
    "time": 1626197189638,
    
    "data":
    {
        "deviceId":"xxx",
        "actionCode": "testAction",
        "inputParams":
        {
            "inputParam1": "value1",
            "inputParam2": "value2"
        }
    }
}
```

**参数说明**

**不同服务执行动作参数细节**

|actionCode|actionCode描述|inputParams|inputParams输入参数描述|
|---|---|---|---|
|devNetworking|设备组网|无||
|SCENE\_EXEC<br>|情景执行<br>|\{<br>"sceneId": "2061743245315117058",<br>"type": 0<br>\}|sceneId：情景ID<br>type: 情景类型，0\-全关，1\-全开，2\-自定义<br>|
|LINKAGE\_EXEC|自动化执行|\{<br>"linkageId": "2061743245315117058"<br>\}||





#### 设备发送消息

当设备执行完动作之后，总是会向云端发送执行结果响应消息。

**Topic：/sys/\{modelId\}/$\{uid\}/thing/service/execute\_reply**



```JSON
{
    "requestId": "45lkj3551234***",
    "time": 1626197189640,
    "code": 0,
    "deviceId":"xxxx",
    "data":
    {
        "actionCode": "testAction",
        "outputParams":
        {
            "outputParam1": "value1",
            "outputParam2": "value2"
        }
    }
}
```



**参数说明**







## 2\.8 数据变更通知

云端数据变化变更如把子设备从拓扑关系中删除，修改设备名称，房间等数据变化，发送消息通知网关。

#### 交互流程

```mermaid
sequenceDiagram
  
  participant 业务系统
  participant MQTT-Server
  participant 网关设备

  业务系统-->>MQTT-Server: 数据变化（网关拓扑禁止、解除禁用或删除子设备等数据变化）

  MQTT-Server->>网关设备: 通知拓扑关系变更/datachange/device/${modelId}/${uid}/notify 
  
  ```



#### 设备接收消息

**如果网关绑定家庭，则通知家庭全局数据变化通知，否则只有单设备通知**

**Topic：/datachange/device/$\{modelId\}/$\{uid\}/notify \(单设备通知\)**



**Topic：/datachange/family/$\{familyId\}/notify \(如果网关绑定家庭，则通知家庭全局数据变化通知）**

```JSON
{
    "requestId": "45lkj355123****",
    "time": 1626197189600,
    "data":
    {    
       "changeData":[ {
            "tableName": "family",
        }],
        "changeEventMsg":"修改家庭"
    }
}


//family
//floor
//room
//device
//deviceStatus
场景绑定
scene
sceneBind
设备组
deviceGroup
deviceGroupMember
```











#### APP接收消息

**Topic：/datachange/family/$\{familyId\}/notify **

```JSON
{
    "requestId": "45lkj355123****",
    "time": 1626197189600,
    "data":
    {    
       "changeData":[ {
            "tableName": "family",
        }]
        "changeEventMsg":"修改家庭"
    }
}
```



**参数说明**



## 2\.9 4G设备远程配置



### 设备主动请求配置信息

数据上行

- 请求Topic：`/sys/${modelId}/${uid}/thing/config/get`

- 响应Topic：`/sys/${modelId}/${uid}/thing/config/get_reply`

**请求数据：**

```JSON

{    
        "requestId": "66666686868",
        "method": "thing.config.get",
        "params": {
                "name":"queryQrCode"
        }
}
```



|参数名|类型|说明|是否必填|
|---|---|---|---|
|requestId|String|唯一流水号|是|
|method|String|请求方法,取值thing\.config\.get|是|
|params|Json|请求的类型。|是|

params中参数：

|参数名|类型|说明|是否必填|
|---|---|---|---|
|name<br>|String|动作<br>queryQrCode:获取二维码<br>~~queryConfig:获取配置~~|是|

- queryQrCode

```JSON

{    
        "requestId": "66666686868",
        "method": "thing.config.get",
        "params": {
                "name":"queryQrCode",
                "oduSnUnique":"外机序列号"
        }
}
```

- uploadOduSnUnique

```JSON

{    
        "requestId": "66666686868",
        "method": "thing.config.get",
        "params": {
                "name":"uploadOduSnUnique",
                "oduSnUnique":"外机序列号"
        }
}
```

- queryConfig

```JSON
{    
        "requestId": "66666686868",
        "method": "thing.config.get",
        "params": {
                "name":"queryConfig"
        }
}
```



**响应数据：**



```JSON
{
  "requestId": "66666686868",
  "code":0，
  "msg":"",
  "data":{}
}
```



|参数名|类型|说明|是否必填|
|---|---|---|---|
|code|Int|结果码。返回0表示成功，返回其他状态码，表示失败。|是|
|msg|String|结果信息|否|
|requestId|String|唯一流水号|是|
|data|Json|接口其他数据返回|否|

data中数据：

查询二维码时：

|参数名|类型|说明|是否必填|
|---|---|---|---|
|expiresIn|Int|token有效时间，单位秒|是|
|token|String|Token|是|



### 配置推送



设备订阅该Topic后，设置配置信息时，物联网平台采用异步推送方式向设备推送信息。

数据下行

- 设备订阅Topic：`/sys/${modelId}/${uid}/thing/config/push`

- 服务端订阅响应Topic：`/sys/${modelId}/${uid}/thing/config/push_reply`



**请求数据：**

```JSON

{    
        "requestId": "66666686868",
        "method": "thing.config.push",
        "params": {
               
        }
}
```



|参数名|类型|说明|是否必填|
|---|---|---|---|
|requestId|String|唯一流水号|是|
|method|String|请求方法，取值thing\.config\.push|是|
|params|Json|推送的配置信息|是|

#### 使能工程配置自动上报

```JSON
{
    "requestId": "1",
    "order": "set property",
    "properties": {
        "projectConfig": {
            "pushCmd": "setReportEn",
            "projCfgReportEn": 1
        }
    }
}
```

#### 设置室内机数量，地暖数量，热水器是否安装，零冷水泵是否安装

下发设置前需要判断外机是否在线 projectConfig\.odu\.online

```JSON
{
    "requestId": "1",
    "order": "set property",
    "properties": {
        "projectConfig": {
            "pushCmd": "acConfig",
            "iduNum": 2,
            "fhNum": 4,
            "waterHeater": 1,
            "zeroPump": 1
           ~~ "pvInstall": 1~~
        }
    }
}
```

用户把fhNum设置为0（未安装）之后，后端把userIdus里面的binFhAddr和binFhPort全部清零



#### 单个房间地暖绑定关系下发（分区功能配置下发）

下发设置前需要判断外机是否在线和对应内机是否在线 

外机在线：projectConfig\.odu\.online

内机在线：下发的projectConfig\.idus\[0\]\.addr 存在于 projectConfig\.onlineIdus 空调内机在线列表上

```JSON
{
    "requestId": "1",
    "order": "set property",
    "properties": {
        "projectConfig": {
            "pushCmd": "bindConfig",
            "idus": [ 
              {
                "addr": 1,          // 空调内机地址
                "bindFhAddr": 1,    // 地暖地址
                "bindFhPort": 5
              }
            ]
        }
    }
}
```

#### 确认端口号

下发设置前需要判断外机是否在线和对应地暖是否在线 

外机在线：projectConfig\.odu\.online

地暖在线：下发的 projectConfig\.fhCtrl\.addr 存在于 projectConfig\.onlineFh地暖在线列表上

```JSON
{
    "requestId": "1",
    "order": "set property",
    "properties": {
        "projectConfig": {
             "pushCmd": "fhCtrl",
                 "fhCtrl": {
                    "addr": 1,    // 地暖地址
                    "port": 1,
                    "status": 1
            }
        }
    }
}
```

#### 提交数据通知4G

```JSON
{
    "requestId": "1",
    "order": "set property",
    "properties": {
        "projectConfig": {
            "pushCmd": "configConfirm",
            "iduNum": 2,
            "fhNum": 4,
            "waterHeater": 1,
            "zeroPump": 1,
~~            "pvInstall": 1,~~
            "idus": [
              {
                "addr": 1,
                "freshAir": 1,
                "anion": 0,
                "faVer": "新风款S350_AIRBOARD-XF",
                "coilModel": 34,
                "bindFhAddr": 1,
                "bindFhPort": 5
              },
              {
                "addr": 3,
                "freshAir": 0,
                "anion": 0,
                "faVer": "普通款S350_AIRBOARD",
                "coilModel": 51,
                "bindFhAddr": 1,
                "bindFhPort": 6
              }
            ],
        }
    }
}
```

4G校验步骤：

确认外机在线，内机在线，并且内机在线地址=idus\[\]\.addr，绑定的地暖在线，在线的内机的参数=idus参数



#### 删除配置

下发设置前需要判断外机是否在线 projectConfig\.odu\.online

```JSON
{
    "requestId": "1",
    "order": "set property",
    "properties": {
        "projectConfig": {
            "pushCmd": "deleteConfig"
        }
    }
}
```

后端需要判断所有空调的bindFhAddr和bindFhPort都是255，才算删除成功





**响应数据：**



```JSON
{
  "requestId": "66666686868",
  "code":0，
  "msg":""
}
```



|参数名|类型|说明|是否必填|
|---|---|---|---|
|code|Int|结果码。返回0表示成功，返回其他状态码，表示失败。|是|
|msg|String|结果信息|否|
|requestId|String|唯一流水号|是|



## 2\.10 OTA升级

### 设备上报OTA模块版本

数据上行。

请求Topic：`/ota/device/inform/${modelId}/${UID}`。

响应Topic：`/ota/device/inform/${modelId}/${UID}/inform_reply`。

设备通过这个Topic上报当前的OTA模块版本信息。

- 上报参数:

```JSON
{
    "requestId": "66666686868",
    "version": "1.0",
    "params": [{
        "deviceId":"xxxxxx",
        "version": "3.5.8.201",
        "moduleId": "MixPadGGL"
    }]
}
```



|参数名|类型|说明|是否必填|
|---|---|---|---|
|requestId|string|唯一流水号|是|
|version|string|协议版本号, 默认1\.0|是|
|params\.deviceId|string|设备id|是|
|params\.version|string|上报的版本号|是|
|params\.moduleId|string|上报的模块id|是|

- 响应参数

```JSON
{
    "code": "200",
    "data": null,
    "requestId": "66666686868",
    "msg": "success"
}
```

### 设备请求OTA升级包信息

数据上行。

请求Topic：`/sys/${modelId}/${UID}/thing/ota/firmware/get`。

响应Topic：`/sys/${modelId}/${UID}/thing/ota/firmware/get_reply`。

```JSON
{
    "requestId": "66666686868",
    "version": "1.0",
    "params": [{
        "moduleId": "MixPadGGL",
        "version": "1.4.05",
        "typeArr" : ["softwareVersion"],
        "language" : "xx"
    }]
}
```

实现是参考 [查询设备固件版本更新状态 255](https://zaq29kpjbx.feishu.cn/wiki/wikcn1gIWg9hYFrTmONZ8IhQLDd)  实现

|参数名|类型|说明|是否必填|
|---|---|---|---|
|requestId|string|唯一流水号|是|
|version|string|协议版本号, 默认1\.0|是|
|params\.deviceId|string|设备id|是|
|params\.moduleId|string|模块id|是|
|params\.version|string|模块版本|是|
|typeArr|Array|Array|systemVersion<br>softwareVersion<br>mcuVersion|
|language|string|String|App语言|

- 响应参数

```JSON
{
    "code": "200",
    "data": {
        "uid": "3fe6a9039c6441cdb1e68065910c3a61",
        "hasUpgrade": true,
        "upgradeInfos": [{
            "type": 4,
            "url": "http://download.orvibo.com/download/202309/mixpadGenie_V0027.0102.2000.1214wifi.ota",
            "md5": "12621f3fd7174fcde92c50a9c171ae01",
            "size": 760,
            "version": "3.5.8.201",
        ~~    "extData": {~~
~~                "key1": "value1",~~
~~                "key2": "value2"~~
~~            }~~
        }
    }],
    "requestId": "66666686868",
    "msg": "success"
}
```

- 响应参数

|参数名|类型|说明|是否必填|
|---|---|---|---|
|code|integer|响应码|是|
|msg|string|结果信息|是|
|requestId|string|唯一流水号|是|
|data\.uid|string|设备uid|是|
|data\.hasUpgrade|boole|有升级|是|
|data\.upgradeInfo|object|看下面的平台推送OTA升级包信息|否|

### 平台推送OTA升级包信息

数据下行。

设备订阅Topic：`/ota/device/upgrade/${modelId}/${UID}`。

设备响应Topic：`/ota/device/upgrade/${modelId}/${UID}/get_reply`。

平台通过这个Topic推送OTA升级包信息， 设备订阅该Topic可以获得升级包信息。

- 下行参数

```JSON
{
        "uid": "3fe6a9039c6441cdb1e68065910c3a61",
        "upgradeInfos": [{
            "type": 4,
            "url": "http://download.orvibo.com/download/202309/mixpadGenie_V0027.0102.2000.1214wifi.ota",
            "md5": "12621f3fd7174fcde92c50a9c171ae01",
            "size": 760,
            "version": "3.5.8.201",
        }
    }],
    "requestId": "66666686868"
}
```

- 推送参数

|参数名|类型|说明|
|---|---|---|
|requestId|string|唯一流水号|
|uid|string|设备uid|
|upgradeInfo\.upgradeType|string|升级类型 \(<br>**通知升级**：**Notification **<br>**~~静默升级~~**~~：~~**~~Silent ~~**<br>**强制升级**：**Forced **<br>\)|
|upgradeInfo\.type|integer|固件类型[固件升级 76](https://zaq29kpjbx.feishu.cn/wiki/wikcn7EzUaw3ttKc3Xl1Nb4TqDF)|
|upgradeInfo\.version|string|升级的版本号|
|upgradeInfo\.url|string|升级包下载地址|
|upgradeInfo\.md5|string|升级包文件md5|
|upgradeInfo\.md5|integer|升级包大小|
|upgradeInfo\.size|Long|文件大小 \(未确认是否能获取\)|
|~~data\.upgradeInfo\.extData~~|~~object~~<br>|~~额外参数 \(未使用\)~~|



## 2\.10 APP通知

#### APP接收家庭通知

设备接收云端发送的参数消息。

**Topic：/app/family/$\{familyId\}/notify**

#### APP接收用户通知

设备接收云端发送的参数消息。

**Topic：/app/user/$\{userId\}/notify**



- 推送参数

|参数名|类型|说明|
|---|---|---|
|requestId|string|唯一流水号|
|time|Long|时间戳|
|data|obj|AppDataVO|

|参数名|类型|说明|
|---|---|---|
|bizCode|string|业务标识唯一|
|familyId|string|家庭id|
|payload|obj|业务标识对应的数据|



```JSON
{
    "requestId": "45lkj3551234***",
    "time": 1626197189638
    "data":
    {    
       "bizCode":"deviceOnline",
       "familyId":"xxxx",
       "payload": {}
    }
}
```

|bizCode|bizCode描述|payload格式|描述|
|---|---|---|---|
|device\.online<br>|设备在离线|\[<br>\{<br>"deviceId":"",<br>"online":1<br>\}<br>\]||
|device\.add|设备添加|\{<br>"deviceList":\[<br><br>\]<br>\}||
|FAMILY\_INVITE|家庭成员邀请|\{<br>"familyInviteId": "4654654654",<br>"receiveNickname": "negro",<br>"receiveAccount": "123\*\*\*\*4567"<br>\}||
|FAMILY\_JOIN<br>|家庭成员申请加入|\{<br>"familyJoinId": "4654654654",<br>"sendNickname": "negro",<br>"sendAccount": "123\*\*\*\*4567"<br>\}||
|FAMILY\_TRANSFER<br>|申请家庭所有权|\{<br>"transferId": "4654654654",<br>"sendNickname": "negro",<br>"sendAccount": "123\*\*\*\*4567"<br>\}||
|FAMILY\_TRANSFER\_REPO<br>|家庭所有权变更<br>|\{<br>"transferId": "4654654654",<br>"ownerNickname": "negro",<br>"ownerAccount": "123\*\*\*\*4567",<br>"type": 1<br>\}|type:1\-接受，2\-拒绝；<br>主动移交时，取1<br>|



# 二、HTTP 通用规范



## 1、GZIP 压缩强制规范

### 1\.1 核心原则

- **全量强制** ：所有客户端发起的 HTTP 请求必须启用 GZIP 压缩。

- **自动协商** ：客户端声明 `Accept-Encoding: gzip`，服务端根据 Content\-Type 和大小自动决策。

- **透明处理** ：客户端自动压缩请求体，服务端自动解压，业务层无感知。

### 1\.2 客户端

- **请求头设置** ：必须包含 `Accept-Encoding: gzip, deflate`；

---

## 2、 请求公共参数



所有请求和响应均采用 JSON 格式，统一使用 `POST`请求和 `RequestBody`



### 2\.1 公共参数

#### 通用参数header（必填）

|参数名|类型|是否必传|说明|
|---|---|---|---|
|appId|string|是|应用唯一标识，用于区域应用身份识别。|
|timestamp|long|是|请求时间戳（毫秒），用于防重放时效性校验（窗口期 ±5 分钟）。<br>必须且只能使用 UTC 时间戳（避免时区问题）|
|random|string|是|随机字符串（UUID/16 位随机数），用于唯一性校验，防止重放攻击。|
|sign|string|是|请求签名，HMAC\-SHA256 哈希转大写，确保参数完整性与防篡改。<br>见2\.3签名生成算法|

#### 认证参数header

|参数名|类型|是否必传|说明|
|---|---|---|---|
|devId|string<br>|是|客户端标识值\(每个app的值位置，设备的唯一标识\)，服务端用于日志分析每个端侧接口调用行为，推荐：安卓\-oaid，苹果\-uuid|
|clientType|string|是|客户端类型枚举（app\_ios/app\_android/app\_web/device/server）|
|Authorization|string|否|认证信息（不需要认证可不传）|

#### 环境参数header

|参数名|类型|是否必传|说明|
|---|---|---|---|
|appVer|string|否|应用版本号，用于兼容性分析。|
|osVer|string|否|操作系统版本，用于兼容性分析。|



### 2\.2 参数传递

- **位置优先级** ：Header 优先于 Body。安全参数与环境参数建议放入 Header，减少 Body 解析开销。

- **一致性要求** ：若参数同时存在于 Header 和 Body，以 Header 为准。

- **编码规范** ：所有参数采用 UTF\-8 编码，特殊字符需 URL Encode。



### 2\.3 签名生成算法

1. **参数收集** ：提取所有非空公共参数及业务参数。

2. **字典排序** ：按字段名 ASCII 码升序排序。

3. **字符串拼接** ：格式为 `key1=value1&key2=value2&appSecret={secret}`。

4. **哈希计算** ：对拼接字符串计算 *HMACSHA256*。

5. **格式转换** ：将哈希结果转换为大写十六进制字符串。



**注意事项** ：

- `sign` 字段本身不参与签名计算。

- 空值、null 值、空字符串不参与签名。

- 复杂对象需序列化为 JSON 字符串后参与签名。

- `appSecret` 仅在客户端本地使用，严禁在网络中传输。



### 2\.4 防重放与安全校验流程



1. **完整性校验** ：检查必填参数（appId, timestamp, **random**, sign）是否存在。

2. **身份校验** ：验证 appId 是否在白名单中且状态正常。

3. **时效性校验** ：验证 timestamp 与服务器时间差是否在允许窗口内（默认 5 分钟）。

4. **唯一性校验** ：检查 **random** 是否已使用，设置 TTL 与时间戳窗口一致。

5. **签名校验** ：服务端按相同规则重新计算签名并比对。



### 2\.5 统一响应结构规范



- **统一响应结构** ：包含 code（错误码）、msg（描述）、requestId（追踪 ID）、timestamp（服务器时间）、businessCode \(简短错误描述\)。

```JSON

{
"code": 0,         *// 业务状态码：**0 **成功**, 其他码错误*
"msg": "success",    *// 提示信息*
"data": {}   *// 业务数据，无数据时为 null,*
"requestId": "a1b2c3d4e5f6g7h8", //响应id
"time": 1776392595154. //响应时间戳
}
```



- **标准错误码** ：

    - 1001\-1003：参数缺失或格式错误。

    - 1004\-1005：签名验证失败。

    - 1006\-1007：Nonce 重复或时间戳过期。

    - 1008：物理标识缺失。

## 3、接口定义规范

- 所有请求和响应均采用 JSON 格式，统一使用 `POST`请求和 `RequestBody`，特殊除外如文件上传等

- 接口定义遵守restfull风格

## 4、接口文档地址

- 文档地址：http://homemate\-iot\-test\.orvibo\.com/doc\.html\#/home

- 说明: 不同模块接口选择对应模块，接口参数说明见在先接口文档地址

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=NmI4ZTA4MjUxMmRlYTJkOGMyNDU4MGJmN2IwYTA1M2ZfMzU2ZGMwZjk2ZDJkMGUxMmE4YTM4YzA1OWQyNDVlZjNfSUQ6NzYzNzM5NjU1ODQwOTY2NTUwNV8xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)





## 5、用户模块\(iot\-user\)

### 5\.1、用户

#### 获取注册/重置/登录/注销/短信验证码 \(cmd=49\)

- URL: `/api/v1/user/smsCode/send`

- accessToken: type=1,3不需要，其他都需要

- 说明:  根据type向指定手机号发送 6 位数字验证码。需具备防刷机制（如同 IP 1分钟限流、同手机号 60秒倒计时限制）。

Request Body:

```JSON

{
  "areaCode" : "86"
  "phone": "13800138000", //手机号
  "type": 1  *// 业务类型：1-登录，2-修改密码，3-忘记密码**, 4-注销账号*
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|areaCode|区域号||true|string||
|phone|手机号||true|string||
|type<br>|*业务类型：1\-登录，2\-修改密码（后端可依此控制短信模板和发送频率），3\-忘记密码**, 4\-注销账号*||true<br>|integer||

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|code|业务状态码；0 表示成功，其他失败|integer|integer|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object<br>||

Response Body:

```JSON
*// 成功*
{
  "code": 0,
  "msg": "发送成功",
  "data": null
}

*// 失败（被防刷策略拦截）*
{
  "code": 429, 
  "businessCode" : "SMS_RATE_LIMIT" // 操作频繁
  "msg": "操作过于频繁，请60秒后重试", 
  "data": null
}

*// 失败（被长时间策略拦截）*
{
  "code": 561, 
  "businessCode" : "SMS_DAY_LIMIT" // 限制24小时
  "msg": "短信发送过多, 请24小时后重试", 
  "data": null
}

*// 失败（被长时间策略拦截）*
{
  "code": 16, 
  "businessCode" : "*USER_NOT_EXZIST*" // type=3 才有返回, 
  "msg": "操作失败, 请检查手机号", 
  "data": null
}
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=Yzg2ZDVmYTI0ZWJkMWZiNzFiMTY1M2EzOTJmMzUyNDdfYjJkYzFhNDUwZDFkZjUxZDAxMDg5ZDEzYmU5NTVkOWJfSUQ6NzYzNzQ1Nzc4Mjg3OTA0NjYyNV8xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 用户（密码/短信）登录  \(cmd=2\)

- URL: `/api/v1/user/login`

- accessToken: 否非必填

- 说明: 校验账号密码，返回用户 Token 和基础信息。 连续失败次数限制

Request Body:

```JSON
{
    "account": "13800138000",
    "type": 1, //1密码登陆，2短信登陆
    "areaCode" : "86" //type==2必传
    "smsCode":"6666", //type==2必传
    "password": "123456" //type=1必传
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|  account|账号或者手机号||true|string||
|areaCode|区号||false|string||
|  type<br>|*短信业务类型：//1密码登陆，2短信登陆*||true<br>|string||
|  smsCode<br>|短信验证码type==2必传<br>||false|string||
|  password|//type=1必传||false|string||

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|code|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|AfResponseDTOData<br>|

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|accessToken|登陆成功返回accessToken|string|string|
|userData<br>|业务响应数据；|object|\.\.\.\.<br>|

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|userId|用户id|||||
|userName|用户名称||||AfRequestDTO|
|createTime|注册时间|||||
|token|手机pushtoken|||||
|source|注册来源|||||
|idc|国家区域|||||

Response Body:

```JSON
{
"code": 0,
"msg": "登录成功",
"data":{
    "accessToken":"ee057f20f883e...."
    "userData" : {
      .........待与App端对齐需要哪些参数
    }
}

{
"code": 400,
"businessCode" : "INVALID_PARAMS" 
"msg": "参数校验不通过",
"data":{}
}

{
"code": 14,
"businessCode" : "CODE_EXPIRED" 
"msg": "验证码过期",
"data":{}
}

{
"code": 15,
"businessCode" : "CODE*_ERROR*" 
"msg": "验证码错误",
"data":{}
}

{
"code": 12,
"businessCode" : "*PWD_ERROR*"  // *USER_NOT_EXZIST 用户不存在也是返回 12 相同msg*
"msg": "用户名或者密码错误",
"data":{}
}

{
"code": 500,
"businessCode" : "xxxx*_ERROR*"  // 错误次数太多等
"msg": "xxxxxx",
"data":{}
}
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZTNmNzBmZTJiODJiODA4MjBhYjUwYzIyZTdmMWM1N2VfYzQ2M2U2N2U0MTgxMjE2NjBhYzhmY2ZmODEwMTBlNzJfSUQ6NzYzNzQ1ODAzMDI0MTcxMzEyMF8xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 用户登出 \(cmd=56\)

- URL: `/api/v1/user/``logout`

- accessToken:需要

- 说明: 校验账号密码，返回用户 Token 和基础信息。

Request Body:

公共参数: [http接口和mqtt设计方案v2](https://zaq29kpjbx.feishu.cn/wiki/OfpWwvofeia39JkBW8Vcctznn6d?open_in_browser=true#share-OxlQdKlDKoMEb8xJBEbc0tjlnbf) \(其中accessToken必填\)

```JSON
{
  "accessToken" : "xxxxxxxxx",
  .......其他的公共参数
}
```

**响应参数**:

Response Body:

```JSON
{
"code": 0,
"msg": "成功",
"data":null
}


{
"code": 500,
"businessCode" : "xxxx*_ERROR*"  
"msg": "退出失败",
"data":null
}
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=YTk3YWE5M2U3NzhmMzkwMDg1NGFhYzQ2ODg2OWExN2ZfZTAzM2E1ODExY2UzZjdkNTMzN2Y2OWM1NGZhNzc1MWJfSUQ6NzYzNzQ1ODQ1NDI4NTk3ODgzM18xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 获取个人信息

- URL: `/api/v1/user/detail`

- accessToken:需要

- 说明: 获取当前登录用户的详细资料（通过 Token 识别用户，无需传 ID）。

Request Body:

公共参数: [http接口和mqtt设计方案v2](https://zaq29kpjbx.feishu.cn/wiki/OfpWwvofeia39JkBW8Vcctznn6d?open_in_browser=true#share-OxlQdKlDKoMEb8xJBEbc0tjlnbf) \(其中accessToken必填\)

```Plain Text
{} *// 无**额外**传参，后端通过 Token 解析 userId*
```

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|code|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|afRequestDTO|

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|userId|用户ID||是|||
|phone|手机号||是|||
|email|邮箱||是|||
|userName|用户名||是 \(可能为空串\)|||
|nickName|昵称||是 \(可能为空串\)|||
|registerType|注册方式||是|||
|avatar|头像||是  \(可能为空串或者默认头像\)|||
|status|状态||0 正常|||

Response Body:

```JSON
{
    "code": 0,
    "msg": "success",
    "data": {
        "userId": "usr_1234567890",
        "phone": "1388000", // 脱敏处理
        "email": "te@example.com", // 脱敏处理
        "userName": "zhangsan",
        "nickName": "张三",
        "registerType": 1,
        "avatar": "https://cdn.example.com/avatar/1.jpg",
        "status": 0
    }
}


{
"code": 500,
"businessCode" : "xxxx*_ERROR*"  
"msg": "获取失败",
"data":null
}
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=OWE2ZmUyNDJjNDUyOGVlZGEwNDQxODA3ZDg2Yjk1NjhfYTllZjM0ZjQ3Y2I5ODA3YTFjNmVlOGQ5ZTcyYTVhZTlfSUQ6NzYzNzQ1ODU2MjcyMTQzNDgyNF8xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 编辑个人信息 \(cmd=70\)

- URL: `/api/v1/user/update`

- accessToken:需要

- 说明: 修改当前用户的昵称、头像等。不支持修改手机号和密码、邮箱（需走单独的验证码/旧密码流程）。

Request Body:

```JSON
{
    "nickName": "李四",
    "avatar": "https://cdn.example.com/avatar/new.jpg",
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|  nickName|用户昵称，参数必须要其中一个有值||false|string||
|  avatar|头像，参数必须要其中一个有值||false<br>|string||

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|code|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|AfResponseDTOData|

Response Body:

```JSON
{
    "code": 0,
    "msg": "修改成功"
}


{
"code": 500,
"businessCode" : "xxxx*_ERROR*"  
"msg": "编辑失败",
"data":null
}
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MmM3MTRlMTU0YjljOTYzODc4ODUwZDI5Yjg2YjVhYzFfNzc5OTgwOTIxZjJlNDk2YjU5N2U4OWQ1NzFmNTdjNzhfSUQ6NzYzNzQ1ODcwMDg1MzA3MTA1OF8xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 获取邮箱验证码 \(cmd=68\)

- URL: `/api/v1/user/email/getCode`

- accessToken:需要

- 说明: 获取邮箱验证码

**请求参数与示例**:

```JavaScript
{
    "email" : "xxxx@.com"  // operationType=1 必填
    "operationType" : "1" // 绑定邮箱
}
```

|参数名称|参数说明|是否必须|数据类型|
|---|---|---|---|
|  email|邮箱号|true|string|
|  operationType|操作类型 \(1=绑定邮箱, 2=更换邮箱\)|true|string|

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|code|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|

Response Body:

```JSON
{
    "code": 0,
    "msg": "发送成功"
}


{
"code": 500,
"businessCode" : "xxxx*_ERROR*"  
"msg": "发送失败",
"data":null
}
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZjZjODEzMTZhMTNhYzhiODUyZWU1ZjUxNGYyOGVmYjhfNDEwMWFkOTdkOGJiM2VmNThlN2UxOWY5MGU3Yjc3NDVfSUQ6NzYzNzQ1ODc1ODU3MDkzNzI5OF8xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 验证邮箱验证码 \(cmd=69\)

- URL: `/api/v1/user/email/valCode`

- accessToken:需要

- 说明: 验证邮箱码

**请求参数与示例**:

```JavaScript
{
    "email" : "xxxx@.com"  // 
    "code" : "xxxx" // 
}
```

|参数名称|参数说明|是否必须|数据类型|
|---|---|---|---|
|  email|邮箱号|true|string|
|  code|验证码|true|string|

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|code|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|AfResponseDTOData|

Response Body:

```JSON
{
"code": 0,
"msg": "验证成功",
"data":{
    "cred":"ee057f20f883e....",
    "credSource":"email"
}


{
"code": 15,
"businessCode" : "CODE*_ERROR*"  
"msg": "验证码错误",
"data":null
}

{
"code": 14,
"businessCode" : "CODE_EXPIRED"  
"msg": "验证码过期",
"data":null
}

{
"code": 500,
"businessCode" : "xxxx*_ERROR*"  
"msg": "验证失败",
"data":null
}
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MjA0YzJkZWZlMDYwM2ExODc3NGE2ODE2N2FlNmNmMGRfZjA1ZWM5YWVjMzliMzBmYTM3NTEwODdkMTJlOTFkNmFfSUQ6NzYzNzQ1ODgyMjY1NTY0MjU4N18xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 绑定/更新邮箱 \(cmd=67\)

- URL: `/api/v1/user/email/bindOrUpdate`

- accessToken:需要

- 说明: 绑定/修改当前用户的邮箱

**请求参数与示例**:

```JavaScript
{
    "email" : "xxxx@.com",
    "cred" : "xxxx"
}
```

|参数名称|参数说明|是否必须|数据类型|
|---|---|---|---|
|  email|邮箱号|true|string|
|  cred|邮箱验证通过签发凭证|true|string|

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|code|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|

Response Body:

```JSON
{
    "code": 0,
    "msg": "操作成功"
}

{
"code": 422,
"businessCode" : "PROCESS_MISSING"  
"msg": "更换邮箱前置验证缺失",
"data":null
}

{
"code": 423,
"businessCode" : "CRED_NO_EXIST"  
"msg": "凭证不存在",
"data":null
}

{
"code": 424,
"businessCode" : "CRED_INVALID"  
"msg": "凭证不正确",
"data":null
}


{
"code": 425,
"businessCode" : "EMAIL_*EXIST*"  
"msg": "邮箱已存在",
"data":null
}

{
"code": 500,
"businessCode" : "xxxx*_ERROR*"  
"msg": "操作失败",
"data":null
}
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=M2RlZDA3NDhmZjI4ZGIxNDdkYjkwNDI5MmQyOTI5YjhfNDgwNDRhMDRhZmNhZGY0MjZkYzYwOTVlMjZlMWFlZDZfSUQ6NzYzNzQ1OTAwMjA5MTkzMjg1M18xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 修改密码 \(cmd=36\)

- URL: `/api/v1/user/password/update`

- accessToken:需要

- 说明: 修改当前用户的密码

**请求示例**:

```JavaScript
{
    "oldPwd": "",
    "newPwd": ""
}
```

**请求参数**:

|参数名称|参数说明|是否必须|数据类型|
|---|---|---|---|
|  oldPwd|原密码|true|string|
|  newPwd|新密码|true|string|

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|code|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|MpResponseDTOData|

**响应示例**:

```JSON
{
    "code": 0,
    "msg": "修改成功",
    "data": null
}


{
"code": 22,
"businessCode" : "PWD*_OLD_ERROR*"  
"msg": "旧密码不正确",
"data":null
}

{
"code": 500,
"businessCode" : "xxxx*_ERROR*"  
"msg": "操作失败",
"data":null
}
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MTc3MDg4ZWU1N2U3YjMzMWNjNzgzMGUzZGYxZGNjYzNfNjViMjQ3MDdlNWY2OGU2NjZmOTY1ODRiNmJmZGEzYmJfSUQ6NzYzNzQ1OTA3MzI2NDg4MDYwOV8xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 重置密码 \(cmd=74\)

- URL: `/api/v1/user/password/rest`

- accessToken:需要

- 说明:  携带上一步拿到的 `smsCode` 和新密码，完成密码修改。此接口不需要用户登录的 `Authorization Token`，因为它本身就是用来找回账号的。

Request Body:

```JSON

{
 "newPassword": "new_md5_encrypted_string" *// 前端加密*
 "phone": "13800138000",
 "smsCode":"6666",
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|newPassword|*前端加密后的密码*||true|||
|  phone|原 cmd 必填业务字段 `phone`||true<br>|string||
|  smsCode|短信验证码||true|string||

**响应参数**:

Response Body:

```JSON
*// 成功*
{
  "code": 0,
  "msg": "操作成功",
  "data": null
}

*{
"code": 400,
"businessCode" : "INVALID_PARAMS" 
"msg": "参数校验不通过",
"data":{}
}

{
"code": 14,
"businessCode" : "CODE_EXPIRED" 
"msg": "验证码过期",
"data":{}
}

{
"code": 15,
"businessCode" : "CODE_ERROR" 
"msg": "验证码错误",
"data":{}
**}*
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MWM1NDZmNDlkYjA5M2FmY2JlNWYyNTI4YmEwODhhNzJfNWMxMDJmNzdjZDU5MmJlNzA4M2QxNTY2ZWUyZTBkODVfSUQ6NzYzNzQ1OTE5NjMxMjg4MjE0N18xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 注销短信验证

- URL: `/api/v1/user/cancelAccount/valCode`

- accessToken: 需要

- 说明:  验证注销账号短信

Request Body:

```JSON

{
 "smsCode":"6666",
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|  smsCode<br>|短信验证码||true|string||

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|code|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|AfResponseDTOData|

Response Body:

```JSON
{
"code": 0,
"msg": "验证成功",
"data":{
    "cred":"ee057f20f883e...."
    "credSource":"sms"
}

{
"code": 15,
"businessCode" : "CODE*_ERROR*"  
"msg": "验证码错误",
"data":null
}

{
"code": 14,
"businessCode" : "CODE_EXPIRED"  
"msg": "验证码过期",
"data":null
}

{
"code": 500,
"businessCode" : "xxxx*_ERROR*"  
"msg": "验证失败",
"data":null
}
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MmVkZGI0MDgyMWM4N2JmZGI3OGM1NTgxMDEyMjRlNTRfM2ZjYzU2NTI1MDZmZTg5MDFkNmM2ZDM0ZTM0OTk5OWJfSUQ6NzYzNzQ1OTM2OTMzNjI0NTE5M18xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

#### 注销账号 \(cmd=343\)

- URL: `/api/v1/user/cancelAccoun``t/confirm`

- accessToken:需要

- 说明:  注销当前登陆账号

Request Body:

```JSON

{
 "cred":"ee057f20f883e....",
 "credSource" : "sms"
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|  cred|注销前置验证通过签发凭证||false|string||
|credSource|凭证签发来源||false|string||

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|code|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|AfResponseDTOData|

Response Body:

```JSON
*{
**    "code": **0,**
    "msg": "操作成功"
**}*
*
*{
"code": 400,
"businessCode" : "INVALID_PARAMS" 
"msg": "参数校验不通过",
"data":{}
}
*
*{
"code": 422,
"businessCode" : "PROCESS_MISSING" // 存在手机号或者邮箱
"msg": "前置验证缺失", 
"data":{}
}*

{
"code": 423,
"businessCode" : "CRED_NO_EXIST"  
"msg": "凭证不存在",
"data":null
}

{
"code": 424,
"businessCode" : "CRED_INVALID"  
"msg": "凭证不正确",
"data":null
}

{
"code": 500,
"businessCode" : "xxxx_ERROR"  
"msg": "操作失败",
"data":null
**}*
```

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=Y2Q3OTcyN2UzZTdlN2E4NWVjNzlkY2I3OGFmZDk5NjZfZTczMTFhMWZmYzZjMTcyMGM3ZTA1MjUyYzI3ODIxNWVfSUQ6NzYzNzQ1OTUzMTQ4OTEwMzA1OF8xNzgxOTQxMTIwOjE3ODIwMjc1MjBfVjM)

### 5\.2、家庭

#### 创建家庭 \(CMD:173\)

- URL: `/api/v1/family/create`

- accessToken:需要

- 说明: 新增一个家庭

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyName|家庭名称|String|true||
|picUrl|家庭图片链接|String|true||
|createdUsingIdc|创建家庭时指定的idc|Integer|false||
|type|家庭类型|Integer|false|0\-默认住宅  1\-酒店<br>不传默认0|

**Request Body:**

```JSON
{
 "familyName": "我的温馨小窝",//家庭名称
 "picUrl": "https://cdn.example.com/family/cover.jpg" //家庭图片
}
```

**响应参数**

| 参数名称            | 说明          | 类型      | schema       |
| --------------- | ----------- | ------- | ------------ |
| familyId        | 家庭id        | String  |              |
| familyName      | 家庭名称        | String  |              |
| picUrl          | 家庭图片        | String  |              |
| idc             | 家庭主人账号idc   | Integer |              |
| createdUsingIdc | 创建家庭时指定的idc | Integer | 为空时取账号的idc   |
| ownerId         | 家庭所有者id     | String  |              |
| showIndex       | 显示顺序        | int     |              |
| createTime      | 创建时间        |         |              |
| updateTime      | 更新时间        |         |              |
| delFlag         | 删除标识        | int     | 0\-正常；1\-已删除 |

**Response Body:**

```JSON
{
    "code": 0,
    "msg": "操作成功",
    "data": {
        "familyId": "2054831220126892034",
        "familyName": "我的家",
        "picUrl": "xxx",
        "homeCode": "550e8400e29b41d4a716446655440000",
        "idc": 1,
        "createdUsingIdc": 902,
        "ownerId": "2054831220084948993",
        "showIndex": 1,
        "createTime": 1778832790000,
        "updateTime": 1778832790000,
        "delFlag": 0
    }
}
```

#### 编辑家庭 \(CMD:174\)

- URL: `/api/v1/family/update`

- accessToken:需要

- 说明: 修改已有家庭的信息

- 围栏，经纬度等数据，建议放二期实现

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|familyName|家庭名称|String|false||
|picUrl|家庭图片链接|String|false||
|longitude|经度|String|false|设置位置|
|latitude|纬度|String|false|设置位置|
|geofence|围栏信息|String|false|围栏信息，json格式|
|position|位置信息|String|false|家庭位置信息，json格式|
|remark|备注信息|String|false|厂商修改的备注，预留字段|
|backgroundStyle|背景图样式|int|false|0:动态；1\~N:具体静态图片|

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|familyId|家庭id|String||
|familyName|家庭名称|String||
|picUrl|家庭图片|String||
|idc|家庭主人账号idc|Integer||
|createdUsingIdc|创建家庭时指定的idc|Integer|为空时取账号的idc|
|ownerId|家庭所有者id|String||
|longitude|经度|String||
|latitude|纬度|String||
|geofence|围栏信息|String||
|position|位置信息|String||
|remark|备注信息|String||
|backgroundStyle|背景图样式|int||
|showIndex|显示顺序|int||
|createTime|创建时间|||
|updateTime|更新时间|||
|delFlag|删除标识|int|0\-正常；1\-已删除|



Response Body:

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": {
    "familyId": "2054831220126892034",
    "familyName":"我的家",
    "picUrl":"xxx",
    "longitude": "113.93041",
    "latitude": "22.53332",
    "geofence": "{\"radius\":500}",
    "position": "{\"province\":\"广东省\",\"city\":\"深圳市\"}",
    "timeZone": "Asia/Shanghai",
    "remark": "深圳总部",
    "idc":1,
    "createdUsingIdc": 902,
    "ownerId": "2054831220084948993",
    "showIndex": 1,
    "createTime": 1778832790000,
    "updateTime": 1778832790000,
    "delFlag": 0
  }
}
```



#### 删除家庭 \(CMD:175\)

- URL: `/api/v1/family/delete`

- accessToken:需要

- 说明: 删除已有家庭

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

Request Body:

```JSON
{
 "familyId": "fam_001"
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功"
}
```



#### 家庭列表 \(CMD:201\)

- URL: `/api/v1/family/list`

- accessToken:需要

- 说明: 获取用户名下所有的家庭

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|type|查询的家庭类型|Integer|false|0\-正常家庭，1\-已删除的带设备的家庭<br>不传默认0|

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|familyId|家庭id|String||
|familyName|家庭名称|String||
|picUrl|家庭图片|String||
|idc|家庭主人账号idc|Integer||
|createdUsingIdc|创建家庭时指定的idc|Integer|为空时取账号的idc|
|ownerId|家庭所有者id|long||
|userType|登录用户的家庭角色，通过这个判断是否展示“共享”标识|int|0\-管理员；1\-普通成员；2\-主人<br>|
|memberCount|家庭成员数量，包括自己|int||
|showIndex|显示顺序|int||
|createTime|创建时间|||
|updateTime|更新时间|||
|delFlag|删除标识|int|0\-正常；1\-已删除|

Response Body:

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": [{
    "familyId": "2054831220126892034",
    "familyName":"我的家",
    "picUrl":"xxx",
    "idc":1,
    "createdUsingIdc": 902,
    "ownerId": "2054831220084948993",
    "showIndex": 1,
    "userType": 2,
    "memberCount": 1,
    "createTime": 1778832790000,
    "updateTime": 1778832790000,
    "delFlag": 0
  }
  ]
}
```



#### 获取家庭详情 \(CMD:241\)

- URL: `/api/v1/family/detail`

- accessToken:需要

- 说明: 获取家庭的信息

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

Request Body:

```JSON
{
 "familyId": "646556455645"
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|familyId|家庭id|String||
|familyName|家庭名称|String||
|picUrl|家庭图片|String||
|idc|家庭主人账号idc|Integer||
|createdUsingIdc|创建家庭时指定的idc|Integer|为空时取账号的idc|
|ownerId|家庭所有者id|String||
|longitude|经度|String||
|latitude|纬度|String||
|geofence|围栏信息|String||
|position|位置信息|String||
|remark|备注信息|String||
|backgroundStyle|背景图样式|int||
|showIndex|显示顺序|int||
|createTime|创建时间|||
|updateTime|更新时间|||
|delFlag|删除标识|int|0\-正常；1\-已删除|

Response Body:

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": {
    "familyId": "2054831220126892034",
    "familyName":"我的家",
    "picUrl":"xxx",
    "idc":1,
    "createdUsingIdc": 902,
    "ownerId": "2054831220084948993",
    "homeType": 0,
    "isDefault": false,
    "longitude": "113.93041",
    "latitude": "22.53332",
    "geofence": "{\"radius\":500}",
    "position": "{\"province\":\"广东省\",\"city\":\"深圳市\"}",
    "timeZone": "Asia/Shanghai",
    "remark": "深圳总部",
    "homeCode": "H123456",
    "backgroundStyle": 0,
    "showIndex": 1,
    "createTime": 1778832790000,
    "updateTime": 1778832790000,
    "delFlag": 0
  }
}
```



#### 恢复已删除家庭 \(CMD:256\)

- URL: `/api/v1/family/restore`

- accessToken:需要

- 说明: 恢复指定家庭

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

**响应参数**

```JSON
{
  "code": 0,
  "msg": "操作成功"
}
```



### 5\.3、楼层

#### 创建楼层 \(CMD:7\)

- URL: `/api/v1/floor/create`

- accessToken:需要

- 说明: 在指定的家庭下创建楼层，支持批量传

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|floorName|楼层名称|String|true||
|roomNameList|房间信息|List\<Room\>|false||

Room

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|roomType|房间类型|int|true||
|roomName|房间名称|String|true||

Request Body:

```JSON
{
  "floorList": [
    {
      "familyId": "2054834835025543170",
      "floorName": "三楼",
      "roomNameList": [
        {
          "roomType": 0,
          "roomName": "客厅"
        },
        {
          "roomType": 1,
          "roomName": "主卧"
        }
      ]
    }
  ]
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

Response Body:

```JSON
{
  "code": 0,
  "msg": "success",
  "data": {
    "floorList": [
      {
        "familyId": "2054834835025543170",
        "floorId": "2054836619584454657",
        "floorName": "一楼",
        "rooms": [
          {
            "roomId": "2054836619592843266",
            "roomName": "客厅",
            "roomType": 0,
            "devices": [],
            "showIndex": 1,
            "createTime": 1778832790000,
            "updateTime": 1778832790000,
            "delFlag": 0
          }
        ],
        "showIndex": 1,
        "createTime": 1778832790000,
        "updateTime": 1778832790000,
        "delFlag": 0
      }
    ]
  }
}
```

#### 编辑楼层 \(CMD:9\)

- URL: `/api/v1/floor/update`

- accessToken: 需要

- 说明: 在指定的家庭下修改楼层

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|floors|楼层信息列表|List\<Floor\>|true|用于修改楼层信息与排序|

**Floor**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|floorId|楼层id|String|true||
|floorName|楼层名称|String|true||
|rooms|房间信息|List\<Room\>|true|用于修改房间信息与排序|
|sort|楼层排序号|int|true||

**Room**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|roomId|房间id|String|true||
|roomName|房间名称名称|String|true||
|sort|房间排序号|int|true||

Request Body:

```JSON
{
    "familyId": "fam_987654321", *// 必传，指定属于哪个家庭*
    "floorId": "楼层id",
    "floorName": "三楼",//房间名称
}
```

Response Body:

```JSON
{
    "code": 0,
    "msg": "保存成功"
}
```

#### 获取楼层列表

- URL: `/api/v1/floor/``list`

- accessToken:需要

- 说明: 获取家庭下所有楼层

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

Request Body:

```JSON
{
 "family": "fam_987654321", *// 必传*
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|floorList|楼层列表|List\<Floor\>||

**Floor**

|参数名称|说明|类型|schema|
|---|---|---|---|
|familyId|房间id|String||
|floorId|楼层id|String||
|floorName|楼层名称|String||
|rooms|房间列表|List\<Room\>||
|showIndex|楼层排序号|int||
|createTime||||
|updateTime||||
|delFlag||||

**Room**

|参数名称|说明|类型|schema|
|---|---|---|---|
|roomId|房间id|String||
|roomName|房间名称|String||
|roomType||||
|devices|房间设备列表|List\<Device\>||
|showIndex|排序号|int||
|createTime||||
|updateTime||||
|delFlag||||

**Device**

|参数名称|说明|类型|schema|
|---|---|---|---|
|deviceId|设备id|String||
|deviceName|设备名称|String||
|properties|设备属性|Object||
|showIndex|设备排序号|int||

Response Body:

```JSON
{
  "code": 0,
  "msg": "success",
  "data": {
    "floorList": [
      {
        "familyId": "2054834835025543170",
        "floorId": "2054836619584454657",
        "floorName": "一楼",
        "rooms": [
          {
            "roomId": "2054836619592843266",
            "roomName": "客厅",
            "roomType": 0,
            "devices": [],
            "showIndex": 1,
            "createTime": 1778832790000,
            "updateTime": 1778832790000,
            "delFlag": 0
          }
        ],
        "showIndex": 1,
        "createTime": 1778832790000,
        "updateTime": 1778832790000,
        "delFlag": 0
      }
    ]
  }
}
```



#### 删除楼层 \(CMD:12\)

- URL: `/api/v1/floor/deleted`

- accessToken:需要

- 说明: 在指定的家庭下删除楼层，该楼层内所有设备挪到默认房间



**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|floorId|楼层id|String|true||

Request Body:

```JSON
{
"familyId": "fam_987654321", *// 必传，指定属于哪个家庭*
"floorId": "fl_111222333" //楼层id
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功"
}
```





### 5\.4、房间

#### 创建房间 \(CMD:8\)

- URL: `/api/v1/room/create`

- accessToken:需要

- 说明: 在指定的楼层下创建房间

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true|方面追踪到家庭，校验权限|
|floorId|楼层Id|String|true||
|roomName|房间名称|String|true||

Request Body:

```JSON
{
    "familyId": "fam_987654321",
    "floorId": "fl_111222333", *// 必传，指定属于哪个楼层*
    "roomName": "主卧"//房间名称
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|roomId|房间id|String||

Response Body:

```JSON
{
    "code": 0,
    "msg": "保存成功",
    "data":
    {
        "roomId": "rm_444555666"
    }
}
```

#### 编辑房间 \(CMD:10\)

- URL: `/api/v1/room/update`

- accessToken:需要

- 说明: 在指定的楼层下创建或修改房间

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true|方面追踪到家庭，校验权限|
|floorId|楼层id|String|true||
|roomId|房间id|String|true||
|roomName|房间名称|String|true||

Request Body:

```JSON
{
    "familyId": "fam_987654321",
    "floorId": "fl_111222333", *// 必传，指定属于哪个楼层*
    "roomId": "rm_13455",
    "roomName": "主卧"//房间名称
}
```



Response Body:

```JSON
{
    "code": 0,
    "msg": "保存成功",
    "data":
    {
        "roomId": "rm_444555666"
    }
}
```

#### 获取房间信息

- URL: `/api/v1/room/detail`

- accessToken:需要

- 说明: 在指定的楼层下创建或修改房间

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true|方面追踪到家庭，校验权限|
|floorId|楼层id|String|true||
|roomId|房间id|String|true||

Request Body:

```JSON
{
    "familyId": "fam_987654321",
    "floorId"："fl_9848948",
    "roomId": "rm_444555666" *// 必传，房间id*
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|roomId|房间id|String||
|roomName|房间名称|String||
|devices|房间设备列表|List\<Device\>||

**Device**

|参数名称|说明|类型|schema|
|---|---|---|---|
|deviceId|设备id|String||
|deviceName|设备名称|String||
|sort|设备排序号|int||

Response Body:

```JSON
{
    "code": 0,
    "msg": "保存成功",
    "data":
    {
        "roomId": "rm_001",
        "roomName": "大主卧"，
        "devices":
        [
            {
                "deviceId": "sn_19873973",
                "deviceName": "射灯"，
                "sort": 1
            }，
            {
                "deviceId": "sn_19873973",
                "deviceName": "吊灯",
                "sort": 2
            }
        ]
    }
}
```



#### 删除房间 \(CMD:13\)

- URL: `/api/v1/room/deleted`

- accessToken:需要

- 说明: 删除当前用户家庭下房间，该房间内所有设备挪到默认房间

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true|方面追踪到家庭，校验权限|
|floorId|楼层id|String|true||
|roomId|房间id|String|true||

Request Body:

```JSON
{
    "familyId": "fam_987654321",
    "floorId"："fl_9848948",
    "roomId": "rm_444555666" *// 必传，房间id*
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

Response Body:

```JSON
{
    "code": 0,
    "msg": "操作成功"
}
```



### 5\.5、家庭成员

#### 查询家庭可选权限列表

- URL: `/api/v1/family/member/permission`

- accessToken:需要

- 说明: 查询可选权限列表

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

**响应参数**

`sceneList[].roomId`: 场景所属房间 ID；`allhouse` 表示全局。

`sceneList[].type`: 场景类型；`0`\-灯光全关，`1`\-灯光全开，`2`\-自定义场景，`11`\-房间全开，`12`\-房间全关，`13`\-夜光，`14`\-明亮，`15`\-柔光。

```JSON
{
    "roomList": [
        {
            "floorId": "2054836619584454657",
            "floorName": "一楼",
            "roomId": "2054836619592843266",
            "roomName": "客厅"
        }
    ],
    "deviceList": [
        {
            "floorId": "2054836619584454657",
            "floorName": "一楼",
            "roomId": "2054836619592843266",
            "roomName": "客厅",
            "deviceId": "2973987383",
            "deviceName": "射灯"
        }
    ],
    "sceneList": [
        {
            "floorId": "2054836619584454657",
            "floorName": "一楼",
            "roomId": "2054836619592843266",
            "roomName": "客厅",
            "sceneNo": "2973987383",
            "sceneName": "全开",
            "type": 1
        }
    ]
}
```



#### 邀请家庭成员 \(CMD:176\)

- URL: `/api/v1/family``/``member/invite`

- accessToken:需要

- 说明: 邀请用户成为家庭成员

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|account|成员账号|String|true||
|familyId|家庭ID|String|true||
|userType|成员类型|int|true|0\-管理员；1\-普通成员|
|permissions|权限|Permission|flase|对于普通成员，需要指定权限|

Permission

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|roomPerms|房间权限|List\<String\>||房间id列表|
|devicePerms|设备权限|List\<String\>||设备id列表，前端做个限定：需要先选了设备对应房间才能选到对应的设备|
|scenePerms|场景权限|List\<String\>||场景id列表|

Request Body:

```JSON
{
    "account": "13806705858",
    "familyId": "fy_123456",
    "type": 1
    "permissions": {
        "roomPerms": ["rm_8984", "rm_87894"],
        "devicePerms": ["sn_27974", "sn_87894"],
        "scenePerms": ["27974", "87894"]
    }
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|familyInviteId|邀请id|String||

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功",
    "data": {
        "familyInviteId": "57746654"
    }
}
```

#### 成员邀请应答 \(CMD:178\)

- URL: `/api/v1/family``/``member/invite/repo`

- accessToken:需要

- 说明: 接受/拒绝邀成为家庭成员

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyInviteId|邀请ID|String|true||
|familyId|家庭ID|String|true||
|type|操作状态<br>|int|true|1\-接受<br>2\-拒绝|

Request Body:

```JSON
{
    "familyInviteId": "dljl494",
    "familyId": "fy_123456",
    "type": 1
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功"
}
```



#### 重新邀请

- URL: `/api/v1/family/member/invite/resend`

- accessToken:需要

- 说明: 

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭ID|String|true||
|userId|重新邀请的用户id|String|true||

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|familyInviteId|邀请id|String|原邀请id|

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功",
    "data": {
        "familyInviteId": "57746654"
    }
}
```



#### 撤销邀请

- URL: `/api/v1/family/member/invite/revoke`

- accessToken:需要

- 说明: 

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭ID|String|true||
|userId|撤销邀请的用户id|String|true||

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|familyInviteId|邀请id|String|原邀请id|

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功",
    "data": {
        "familyInviteId": "57746654"
    }
}
```



#### 家庭成员列表 \(CMD:179\)

- URL: `/api/v1/family``/``member/list`

- accessToken:需要

- 说明: 获取家庭下的所有成员

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyIds|家庭id列表|List\<String\>|true||

Request Body:

```JSON
{
    "familyIds": ["645854656456"]
}
```

**响应参数**

`userType`: 成员类型 \(Integer; 0\-管理员, 1\-普通成员, 2\-所有者\)

`status`: 成员状态 \(Integer; 0\-邀请待加入, 1\-已加入\)

`applyOwner`: 当前家庭成员是否有待处理的家庭所有权申请\(Integer; 0\-否, 1\-是\)，用于申请家庭所有权

```JSON
{
    "code": 0,
    "msg": "成功",
    "data": [
        {
            "familyUserId": "456546545654",
            "familyId": "646545",
            "userId": "5465456",
            "userName": "nige",
            "phone": "180****001",
            "email": "989***@qq.com",
            "userType": 0,
            "nicknameInFamily": "ago",
            "mark": "ergo",
            "status": 1,
            "applyOwner": 0
        }
    ]
}
```



#### 家庭成员详情

- URL: `/api/v1/family/member/detail`

- accessToken:需要

- 说明: 获取家庭下成员详情

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|memberUserId|家庭成员Id|String|true||

**响应参数**

`status`: 成员状态 \(Integer; 0\-邀请待加入, 1\-已加入\)

`invitedSource`: status=0 时当前登录用户是否为邀请来源 \(Integer;0\-否, 1\-是\)，用于重新/撤销邀请

```JSON
{
    "code": 0,
    "msg": "成功",
    "data": {
        "userId": "user_001",
        "nickName": "sfx",
        "account": "180****001",
        "mark": "ergo",
        "userType": 0,
        "status": 1,
        "invitedSource": 0,
        "permissions": {
            "roomList": [
                {
                    "floorId": "2054836619584454657",
                    "floorName": "一楼",
                    "roomId": "2054836619592843266",
                    "roomName": "客厅",
                    "enable": 1
                }
            ],
            "deviceList": [
                {
                    "floorId": "2054836619584454657",
                    "floorName": "一楼",
                    "roomId": "2054836619592843266",
                    "roomName": "客厅",
                    "deviceId": "2973987383",
                    "deviceName": "射灯",
                    "enable": 1
                }
            ],
            "sceneList": [
                {
                    "floorId": "2054836619584454657",
                    "floorName": "一楼",
                    "roomId": "2054836619592843266",
                    "roomName": "客厅",
                    "sceneNo": "2973987383",
                    "sceneName": "全开",
                    "type": 1,
                    "enable": 1
                }
            ]
        }
    }
}
```







#### 移除家庭成员 \(CMD:202\)

- URL: `/api/v1/family``/``member/remove`

- accessToken:需要

- 说明: 移除家庭成员

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|userId|移除的用户id|String|true||

Request Body:

```JSON
{
    "userId": "user_11" *// 必传，用户userId*
    "familyId": "fy_123456" *// 必传,家庭id*
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功"
}
```



#### 家庭成员主动退出 \(CMD:203\)

- URL: `/api/v1/``family/member``/leave`

- accessToken:需要

- 说明: 家庭成员主动退出

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

Request Body:

```JSON
{
    "familyId": "fy_123456"
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功"
}
```



#### 家庭成员信息更新 \(CMD:207\)

- URL: `/api/v1/``family/member``/update`

- accessToken:需要

- 说明: 家庭成员更新：修改备注，设置/解除管理员，权限变更

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|userId|成员id|String|true||
|mark|备注|String|false|备注|
|userType|家庭成员角色|int|false|变更后的角色，只是修改备注或权限时，不传 ; 0\-管理员, 1\-普通成员|
|permissions|权限|Permission|flase|变更后的权限列表，仅对 userType=1 生效;<br>每次都要传**全量权限列表****，**关闭房间的权限时，要连带把房间内的设备跟场景也关掉|

Request Body:

```JSON
{
    "familyId": "fy_123456",
    "userId": "13806705858",
    "mark": "mark_test",
    "type": 1,
    "permissions": {
        "roomPerms": ["8984", "87894"],
        "devicePerms": ["27974", "87894"],
        "scenePerms": ["27974", "87894"]
    }
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功"
}
```



#### 申请加入家庭 \(CMD:226，232\)

- URL: `/api/v1/``family/member``/join`

- accessToken:需要

- 说明: 申请加入家庭或申请家庭所有权；

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|adminUserId|管理员id|String|false|接收和审批申请的管理员id,不传默认发给家庭owner|

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|familyJoinId|邀请id|String||

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功",
    "data": {
        "familyJoinId": "397493749797348"
    }
}
```



#### 加入家庭应答 \(CMD:227\)

- URL: `/api/v1/``family/member``/join/repo`

- accessToken:需要

- 说明: 加入家庭应答，普通成员默认给所有房间和设备权限；

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyJoinId|邀请ID|String|true||
|familyId|家庭ID|String|true||
|type|操作类型|Integer|true|1\-接受<br>2\-拒绝|

Request Body:

```JSON
{
    "familyJoinId": "khjdksh494",
    "familyId": "fam_123456",
    "status": "ACCEPTED"
}
```

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功"
}
```



#### 移交家庭所有权 \(CMD:231\)

- URL: `/api/v1/family/owner/transfer`

- accessToken:需要

- 说明: 家庭主人主动移交家庭所有权给家庭成员，移交后原主人默认当管理员，可在消息通知中再调 移除家庭成员接口将原主人删掉

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|userId|移交给的成员id|String|true||

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

Response Body:

```JSON
{
    "code": 0,
    "msg": "成功"
}
```



#### 申请家庭所有权

- URL: `/api/v1/family/owner/apply`

- accessToken:需要

- 说明: 家庭成员主动申请所有权

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|transferId |转移申请id|String||

```JSON
{
    "code": 200,
    "msg": "成功",
    "data": {
        "transferId": "45464597987"
    }
}
```



#### 申请家庭所有权应答

- URL: `/api/v1/family/owner/apply/repo`

- accessToken:需要

- 说明: 家庭成员申请所有权审批

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|transferId|转移申请id|String|true||
|type|操作类型|Integer|true|1\-接受<br>2\-拒绝|

**响应参数**

|参数名称|说明|类型|schema|
|---|---|---|---|
|||||

```JSON
{
    "code": 0,
    "msg": "成功"
}
```



#### 家庭所有权申请列表

- URL: `/api/v1/family/owner/apply/list`

- accessToken:需要

- 说明: 家庭所有权申请列表

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

**响应参数**

```JSON
{
    "code": 0,
    "msg": "成功",
    "data": [
        {
            "transferId": "45464597987",
            "familyId": "123456",
            "sendUserId": "2054831220084948994",
            "nickName": "sfx",
            "account": "180****001",
            "status": 0,
            "createTime": 1778832790000,
            "updateTime": 1778832790000,
            "delFlag": 0
        }
    ]
}
```





#### 查询成员角色

- URL: `/api/v1/family/member/role`

- accessToken:需要

- 说明: 当前登录用户在家庭中已生效的权限角色

**请求参数**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

**响应参数**

`userType`: 当前用户家庭角色\(Integer; 0\-管理员, 1\-普通成员, 2\-主人\)

```JSON
{
    "code": 0,
    "msg": "成功",
    "data": {
        "userId": "2054831220084948993",
        "userType": 2,
        "nickname": "sfx",
        "account": "180****001"
    }
}
```



## 6、设备模块\(/iot\-device/\)



### 获取Mixpad二维码Token （设备）



接口地址:/iot\-device/api/v1/device/qrcode/token

请求方式:POST

请求数据类型:application/json

接口描述:主机绑定

```JSON
{
    "uid": "45lkj355123****"，
    "mac":"xxxx"
}
```

**参数说明**

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|status<br>|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义，不使用可变参数|object|ResponseDTOData|

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|token|token参数|string||
|expiresIn|过期时间600秒,10分钟|long||





### 查询mixpad二维码信息 （APP）



接口地址:/iot\-device/api/v1/device/qrcode/query

请求方式:POST

请求数据类型:application/json

响应数据类型:\`*/*\` 

接口描述:主机绑定

**请求示例**:

```JavaScript
{
    "token": "token"
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|token|设备/主机唯一标识||true|string||



**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|status|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|GbResponseDTOData|
|data\.uid|设备uid|string||



**响应示例**:

```JavaScript
{
    "status": 0,
    "data": {
        "uid":"xxxxx"
    }
}
```



### 扫描绑定 \(APP扫描token绑定原215\)

接口地址:/iot\-device/api/v1/device/bind

请求方式:POST

请求数据类型:application/json

响应数据类型:\`*/*\` 

接口描述:主机绑定

**请求示例**:

```JavaScript
{
    "token": "token",
    "familyId": "familyId_001",
    "uid":"uid"
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|uid|设备/主机唯一标识||true|string||
|token|绑定token||true|string||
|familyId|家庭id||true|string||
|language|语言:zh||true|||



**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|status|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|GbResponseDTOData|



|参数名称|参数说明|类型|schema|
|---|---|---|---|
|familyId|家庭id|string||
|roomId|房间id|string||
|deviceId|设备id|string||
|deviceName|设备名称|string||
|extAddr|设备mac|string||
|uid|设备uid|string||
|modelId|modelId产品型号|string||
|deviceType|设备类型|int||
|subDeviceType|设备子类型|int||
|subDevList|子设备列表|string||
|subDevList\[\]\.deviceId|设备id|string||
|subDevList\[\]\.deviceName|设备名称|string||
|subDevList\[\]\.extAddr|设备mac|string||
|subDevList\[\]\.uid|设备uid|string||
|subDevList\[\]\.modelId|modelId产品型号|string||
|subDevList\[\]\.deviceType|设备类型|int||
|subDevList\[\]\.subDeviceType|设备子类型|int||



**响应示例**:

```JavaScript
{
    "status": 0,
    "data": {}
}
```

### 

### 





### 事件通知







### 网关开启组网

- URL: /iot\-device/api/v1/device/search

- accessToken:需要

- 说明: 通知网关开启组网

**请求示例**:

```JavaScript
{
    "uid": "uid_001",
    "familyId": "familyId_001"
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|uid|设备/主机唯一标识||true|string||
|familyId|家庭id||true|string||
|language|语言:zh||true|||

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|status|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|GbResponseDTOData|



|参数名称|参数说明|类型|schema|
|---|---|---|---|
|familyId|家庭id|string||
|roomId|房间id|string||
|deviceId|设备id|string||
|deviceName|设备名称|string||
|extAddr|设备mac|string||
|uid|设备uid|string||
|modelId|modelId产品型号|string||
|deviceType|设备类型|int||
|subDeviceType|设备子类型|int||
|subDevList|子设备列表|string||
|subDevList\[\]\.deviceId|设备id|string||
|subDevList\[\]\.deviceName|设备名称|string||
|subDevList\[\]\.extAddr|设备mac|string||
|subDevList\[\]\.uid|设备uid|string||
|subDevList\[\]\.modelId|modelId产品型号|string||
|subDevList\[\]\.deviceType|设备类型|int||
|subDevList\[\]\.subDeviceType|设备子类型|int||



**响应示例**:

```JavaScript
{
    "status": 0,
   
    "uid": "uid_001",
    "data": {}
}
```

### 删除设备



- URL: /iot\-device/api/v1/device/delete

- accessToken:需要

- 说明: 邀请用户成为家庭成员

**请求示例**:

```JavaScript
{
    "deviceId": "dev_001",
    "familyId": "familyId_001"
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|deviceId|设备/主机唯一标识||true|string||
|familyId|家庭id||true|string||

**响应示例**:

```JavaScript
{
    "status": 0,
   
    "uid": "uid_001",
    "data": {}
}
```



### **修改设备名称**

**接口地址**:`/iot-device/api/v1/device/edit`
**请求方式**:`POST`
**请求数据类型**:`application/json`
**响应数据类型**:*`/`*
**接口描述**:修改设备信息

**请求示例**:

```JavaScript
{
   
    "deviceId": "dev_001",
    "deviceName": "灯001"
}
```

**请求参数**:



**响应参数**:

**响应示例**:

```JavaScript
{
    "status": 0,
   
    "uid": "uid_001",
    "data": {}
}
```



### 修改设备房间

**接口地址**:`/iot-device/api/v1/device/room/edit`
**请求方式**:`POST`
**请求数据类型**:`application/json`
**响应数据类型**:*`/`*
**接口描述**: 修改设备房间信息

**请求参数**:



**响应参数**:

**响应示例**:

```JavaScript
{
    "status": 0,
    "serial": 10001,
    "uid": "uid_001",
    "data": {}
}
```





### 设备参数设置



**接口地址**:`/iot-device/api/v1/device/param/set`
**请求方式**:`POST`
**请求数据类型**:`application/json`
**响应数据类型**:*`/`*
**接口描述**: 设备参数设置



**请求参数**:



**响应参数**:

**响应示例**:

```JavaScript
{
    "status": 0,
    "data": {}
}
```



### 



### 设备控制（CMD：15 ）



- URL: /iot\-device/api/v1/device/ctrl

- accessToken:需要

- 说明: 邀请用户成为家庭成员

**请求示例**:

```JavaScript
{
    "deviceId": "dev_001",
    "uid": "xxx",
    "properties": {
    
    }
}
```

**请求参数**:

|参数名称|参数说明|**类型**|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|deviceId|设备/主机唯一标识|string|true|string||
|uid|绑定网关|string|true|string||
|properties|下发属性值的集合，key 为属性 code，value 为属性值。<br>|obj<br>|true|设备支持的属性信息。数据为 JSON 可解析，`key` 是属性code，`value` 是下发设备属性的值。||

**响应参数**:

**响应示例**:

```JavaScript
{
    "status": 0,
    "data": {
        "requestId":"xxxx"
    }
}
```

#### 物模型设备查找（CMD：15 ）

#### 物模型设备按键绑定 （CMD：15 ）





### *获取家庭下设备列表*



**接口地址**:`/iot-device/api/v1/device/list`
**请求方式**:`POST`
**请求数据类型**:`application/json`
**响应数据类型**:*`/`*
**接口描述**: *获取设备拓扑列表*

**请求示例**:

```JavaScript
{
    "uid": "uid_001",
    "familyId": "familyId_001"
}
```

**请求参数**:

|参数名称|参数说明|是否必须|数据类型|
|---|---|---|---|
|uid|设备/主机唯一标识|true|string|
|familyId|家庭id|true|string|
|language|语言:zh|true||

**响应示例**:

```JavaScript
{
    "status": 0,
    "uid": "uid_001",
    "data": {}
}
```

### 获取单个设备状态



**接口地址**:`/iot-device/api/v1/device/status`
**请求方式**:`POST`
**请求数据类型**:`application/json`
**响应数据类型**:*`/`*
**接口描述**: 查看设备状态信息



**请求示例**:

```JavaScript
{
    "deviceId": "dev_001",
    "familyId": "familyId_001"
}
```

**请求参数**:

|参数名称|参数说明|in|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|deviceId|设备/主机唯一标识||true|string||
|familyId|家庭id||true|string||

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|status|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|GbResponseDTOData|



|参数名称|参数说明|类型|schema|
|---|---|---|---|
|statusId|设备状态id|string||
|deviceId|设备id|string||
|uid|绑定uid|string||
|online|是否在线|int||
|properties|设备属性状态|Obj||



**响应示例**:

```JavaScript
{
    "status": 0,
    "data": {
        "statusId":"xx",
        "deviceId":"dev_01",
        "uid":"uid_01",
        "online":0,
        "properties":{
            "color":"red",
            "brightness":50
        }
    }
}
```





### 批量获取设备状态



**接口地址**:`/iot-device/api/v1/device/status`/list
**请求方式**:`POST`
**请求数据类型**:`application/json`
**响应数据类型**:*`/`*
**接口描述**: 查看设备状态信息



**请求示例**:

```JavaScript
{
    "deviceIds": ["dev_001","dev_002"],
    "familyId": "familyId_001"
}
```

**请求参数**:

|参数名称|参数说明|是否必须|数据类型|
|---|---|---|---|
|deviceId|设备/主机唯一标识|true|string|
|familyId|家庭id|true|string|

**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|status|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|GbResponseDTOData|



|参数名称|参数说明|类型|schema|
|---|---|---|---|
|statusId|设备状态id|string||
|deviceId|设备id|string||
|uid|绑定uid|string||
|online|是否在线|int||
|properties|设备属性状态|Obj||



**响应示例**:

```JavaScript
{
    "status": 0,
    "data": [
        {
            "statusId":"xx",
            "deviceId":"dev_01",
            "uid":"uid_01",
            "online":0,
            "properties":{
                "color":"red",
                "brightness":50
            }
        }
    ]
}
```



### *添加设备组*

- **URL**: `/api/v1/deviceGroup/add`

- **请求方式**: POST

- **Content\-Type**: application/json



2\.3 请求参数



|参数名|类型|必填|说明|
|---|---|---|---|
|familyId|string|是|家庭 ID|
|groupName|string|是|设备组名称|
|groupType|int|是|组类型|
|roomId|string|是|房间 ID|
|properties|string|是|设备组属性JSON|
|groupMemberList|List|否|组成员列表（可选，创建时可直接添加成员）|
|groupMemberList\[\]\.deviceId|string|否|设备 ID|
|groupMemberList\[\]\.uid|string|否|用户 ID|

```JSON
{
  "familyId": "45lkj355123****",
  "groupName": "客厅灯组",
  "roomId": "room_001",
  "groupType": 1,
  "properties":"",
  "groupMemberList": [
    {
      "deviceId": "device_001",
      "uid": "user_001"
    },
    {
      "deviceId": "device_002",
      "uid": "user_001"
    }
  ]
}
```



响应参数

```JSON
{
  "code": 0,
  "msg": "success",
  "data": {
    "familyId": "45lkj355123****",
    "groupId": "group_001",
    "groupName": "客厅灯组",
    "groupType": 1,
    "roomId": "room_001",
    "delFlag": 0,
    "updateTime": 1779193674445,
    "createTime": 1779193674445,
    "groupMemberList": [
      {
        "deviceId": "device_001",
        "uid": "user_001",
        "groupMemberId": "group_member_001",
        "delFlag": 0,
        "updateTime": 1779193674442,
        "createTime": 1779193674445,
        "bindret": 0
      },
      {
        "deviceId": "device_002",
        "uid": "user_001",
        "groupMemberId": "group_member_001",
        "delFlag": 0,
        "updateTime": 1779193674441,
        "createTime": 1779193674445,
        "bindret": 0
      }
    ]
  }
}
```

---



### **网关上报添加底壳继电器设备列表**

**接口信息**

- **URL**: `/api/v1/device/gateway/relay/add`

- **请求方式**: POST

- **Content\-Type**: application/json

- **认证**: 设备端签名校验，无需 accessToken

- **说明**: 网关上报底壳继电器设备列表。服务端按 `deviceList[].localDevId` 判断新增或更新：不存在则新增，已存在则更新；`localDevId` 不能为空且同一次请求内不能重复。

**请求参数**

**请求示例**

```JSON
{
  "uid": "gateway-uid-001",
  "deviceList": [
    {
      "localDevId": "relay-01",
      "familyId": "family-001",
      "uid": "gateway-uid-001",
      "gdid": 2,
      "parentId": "1800000000000000000",
      "mac": "A1B2C3D4E5F6",
      "endpoint": 1,
      "profileId": "0104",
      "deviceName": "底壳继电器",
      "appDeviceId": 1001,
      "deviceType": "switch",
      "subDeviceType": "relay",
      "category": "switch",
      "subCategory": "relay",
      "roomId": "room-001",
      "company": "ORVIBO",
      "modelId": "2000000891",
      "versionCode": "1.0.0",
      "shortAddr": "0x1234",
      "isPreset": 0,
      "isDeleted": 0,
      "protocol": "zigbee"
    }
  ]
}
```

**响应参数**

**响应示例**

```JSON
{
  "code": 0,
  "msg": "success",
  "requestId": null,
  "time": 1718000000000,
  "data": [
    {
      "deviceId": "1800000000000000001",
      "localDevId": "relay-01",
      "familyId": "family-001",
      "uid": "gateway-uid-001",
      "gdid": 2,
      "parentId": "1800000000000000000",
      "mac": "A1B2C3D4E5F6",
      "endpoint": 1,
      "profileId": "0104",
      "deviceName": "底壳继电器",
      "appDeviceId": 1001,
      "deviceType": "switch",
      "subDeviceType": "relay",
      "zoneId": null,
      "roomId": "room-001",
      "irDeviceId": null,
      "company": "ORVIBO",
      "modelId": "2000000891",
      "versionCode": "1.0.0",
      "blueExtAddr": null,
      "shortAddr": "0x1234",
      "isPreset": 0,
      "authority": null,
      "informFlag": null,
      "tzFlag": null,
      "deviceModelType": null,
      "syncVersion": 1718000000000,
      "createTime": 1718000000000,
      "updateTime": 1718000000000,
      "delFlag": 0,
      "category": "switch",
      "subCategory": "relay",
      "protocol": "zigbee",
      "capMappings": null,
      "nameI18n": null,
      "hvacIduAddr": null,
      "hvacOduCode": null
    }
  ]
}
```







## 7、数据同步模块（iot\-data\-sync）



#### APP数据同步（家庭、房间、楼层、设备表、状态表）

- URL: /iot\-data\-sync/api/v1/dataSync/incremental

- accessToken:需要

- 说明: 邀请用户成为家庭成员

**请求示例**:

```JavaScript
{
        "familyId": "2056294062428758018",
        "requestId": "req_xxx",
        "syncTypes": [
                {
                        "offset": 1779193674447,
                        "tabName": "family"
                }
        ],
        "uid": "uid_xxx",
        "userId": 1111
}
```

**请求参数**:

|参数名称|参数说明|类型|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|familyId|家庭id|string|true|string||
|syncTypes|同步表|object|true|||
|syncTypes\[\]\.tableName|表名|string|true|||
|syncTypes\[\]\.offset|上次同步数据位置 毫秒单位|long|true|||
|uid|uid|string|true|||
|userId|用户id|long|true|||



#### 主机数据同步（家庭、房间、楼层、设备表、状态表）

- URL: /iot\-data\-sync/api/v1/dataSync/incremental/device

- accessToken:需要

- 说明: 邀请用户成为家庭成员

**请求示例**:

```JavaScript
{
        "familyId": "2056294062428758018",
        "requestId": "req_xxx",
        "syncTypes": [
                {
                        "offset": 1779193674447,
                        "tabName": "family"
                }
        ],
        "uid": "uid_xxx",
        
}
```

**请求参数**:

|参数名称|参数说明|类型|是否必须|数据类型|schema|
|---|---|---|---|---|---|
|familyId|家庭id|string|true|string||
|syncTypes|同步表|object|true|||
|syncTypes\[\]\.tableName|表名|string|true|||
|syncTypes\[\]\.offset|上次同步数据位置 毫秒单位|long|true|||
|uid|uid|string|true|||





**响应参数**:

|参数名称|参数说明|类型|schema|
|---|---|---|---|
|status|业务状态码；0 表示成功，其他值沿用旧协议状态码|integer\(int32\)|integer\(int32\)|
|data|业务响应数据；字段由对应 ResponseDTO 固定定义|object|GbResponseDTOData|



#### 设备影子数据结构

```YAML
{
        "deviceId": "2060276373940043778",
        "modelId": "71b94d0309094d1e9c678e4c21bbf878",
        "uid": "49b1f423462d4df8b07d93a45a90fa3f",
        "properties": {//设备属性
          "TransitionOffTime": 2000,
          "TransitionOnTime": 2000,
          "PowerOnState": "keep",
          "ColorTemp": 6000,
          "Brightness": 70,
          "Power": true
        },
        "online": 1,//设备在离线状态
        "delFlag": 0//设备删除标识
}
```







## 8、智能模块\(iot\-smart\)

默认：所有接口都要传 access token

### 8\.1、场景管理

#### 创建场景 \(cmd=191\)

- URL: `/iot-smart/api/v1/smart/scene/create`

- 说明:  新建场景

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|sceneName|场景名称|String|true||
|pic|图标样式|int|true||
|roomId|房间ID|String|true|"allHouse" 代表全局场景|
|actionList|绑定的任务列表|List\<Action\>|false||

**Action**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|itemType|任务类型|int|true|1\-设备 2\-场景 3\-自动化 11\-音乐 12\-语音播报 21\-布防撤防 22\-通知|
|itemId<br>|设备id|String|false|根据不同type, 存执行的设备id或mixpad主机设备id<br>还有自动化ID或场景ID|
|outPut|执行指令|String|true|JSON格式，跟物模型关联；同时要支持 音乐、语音播报、布防撤防、通知 的能力|
|delayTime|延时时长|int|true|单位秒，0代表立即执行|

Request Body:

```JSON
{
    "familyId": "64646456989",
    "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
    "sceneName": "回家模式",
    "pic": 1,
    "roomId": "0",
    "actionList" [
        {
            "itemType": 1,
            "itemId": "549846654",
            "outPut": "{\"switch\": \"on\"}",
            "delayTime": 20
        }
    ]
}
```

Response Body:

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": {
      "sceneId": "546465465465",
      "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
      "familyId": "64646456989",
      "sceneName": "回家模式",
      "pic": 1,
      "type": 2, //场景类型：0-灯光全关;1-灯光全开;2-自定义场景;11-房间全开；12-房间全关;
                   //13-夜光;14-明亮;15柔光
      "roomId": "546654654564",
      "bindList": [
        {
          "sceneBindId": "64645465654",
          "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
          "itemType": 1,
          "itemId": "549846654",
          "outPut": "{\"switch\": \"on\"}",
          "delayTime": 20,
          "showIndex": 1,
          "createTime": 1778832790000,
          "updateTime": 1778832790000,
          "delFlag": 0
        }
      ],
      "showIndex": 1,
      "createTime": 1778832790000,
      "updateTime": 1778832790000,
      "delFlag": 0
    }
}
```



#### 编辑场景 

- URL: `/iot-smart/api/v1/smart/scene/update`

- 说明:  编辑场景基本信息

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|sceneNo|场景编号|String|true||
|sceneName|场景名称|String|false||
|pic|图标样式|int|false||
|roomId|房间ID|String|false|更新成全局传"allHouse" |
|actionAddList|新增的动作列表||||
|actionModifyList|更新的动作列表|||仅支持更新outPut和delayTime|
|actionDeleteList|删除的动作列表||||

Request Body:

```JSON
{
  "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
  "familyId": "64646456989",
  "sceneName": "回家模式",
  "pic": 1,
  "roomId": "546654654564",
  "actionAddList": [
    {
      "itemType": 1,
      "outPut": "{\"switch\": \"on\"}",
      "delayTime": 20,
      "itemId": "6464654566"
    },
    {
      "itemType": 3,
      "outPut": "{\"switch\": \"on\"}",
      "delayTime": 60,
      "itemId": "6465454564"
    }
  ],
  "actionDeleteList": [
    {
      "sceneBindId": "64645465654"
    },
    {
      "sceneBindId": "64645765654"
    }
  ],
  "actionModifyList": [
    {
      "sceneBindId": "646454665654",
      "outPut": "{\"switch\": \"on\"}",
      "delayTime": 20
    },
    {
      "sceneBindId": "646454665650",
      "outPut": "{\"switch\": \"on\"}",
      "delayTime": 60
    }
  ]
}
```

Response Body:

```JSON
{
  "sceneId": "546465465465",
  "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
  "familyId": "64646456989",
  "sceneName": "回家模式",
  "pic": 1,
  "roomId": "546654654564",
  "actionList": [
    {
      "sceneBindId": "64645465654",
      "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
      "itemType": 1,
      "outPut": "{\"switch\": \"on\"}",
      "delayTime": 20,
      "itemId": "68465146545",
      "showIndex": 1,
      "createTime": 1778832790000,
      "updateTime": 1778832790000,
      "delFlag": 0
    }
  ],
  "showIndex": 1,
  "createTime": 1778832790000,
  "updateTime": 1778832790000,
  "delFlag": 0
}
```

#### 删除场景 

- URL: `/iot-smart/api/v1/smart/scene/delete`

- 说明:  删除场景

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|sceneNo|场景编号|String|true||

Request Body:

```JSON
{
  "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
  "familyId": "64646456989"
}
```

Response Body:

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": {
    "sceneNo": "a1b2c3d4e5f6789012345678abcdef00"
  }
}
```

#### 查询场景详情

- URL: `/iot-smart/api/v1/smart/scene/detail`

- 说明:  场景详情

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|sceneNo|场景编号|String|true||

Request Body:

```JSON
{
  "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
  "familyId": "64646456989"
}
```

Response Body:

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": {
      "sceneId": "546465465465",
      "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
      "familyId": "64646456989",
      "sceneName": "回家模式",
      "pic": 1,
      "roomId": "546654654564",
      "bindList": [
        {
          "sceneBindId": "64645465654",
          "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
          "itemType": 1,
          "outPut": "{\"switch\": \"on\"}",
          "delayTime": 20,
          "itemId": "6465456654",
          "showIndex": 1,
          "createTime": 1778832790000,
          "updateTime": 1778832790000,
          "delFlag": 0
        }
      ],
      "showIndex": 1,
      "createTime": 1778832790000,
      "updateTime": 1778832790000,
      "delFlag": 0
    }
}
```

#### 查询家庭场景列表

- URL: `/iot-smart/api/v1/smart/scene/list`

- 说明:  家庭场景列表

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

Request Body:

```JSON
{
  "familyId": "64646456989"
}
```

Response Body:

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": [
    {
      "sceneId": "546465465465",
      "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
      "familyId": "64646456989",
      "sceneName": "回家模式",
      "pic": 1,
      "roomId": "546654654564",
      "showIndex": 1,
      "createTime": 1778832790000,
      "updateTime": 1778832790000,
      "delFlag": 0
    }
  ]
}
```

#### 执行场景 

- URL: `/iot-smart/api/v1/smart/scene/execute`

- 说明:  执行场景

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|sceneNo|场景编号|String|true||

Request Body:

```JSON
{
  "sceneNo": "a1b2c3d4e5f6789012345678abcdef00",
  "familyId": "64646456989"
}
```

Response Body:

```JSON
{
  "code": 0,
  "msg": "操作成功"
}
```



### 8\.2 自动化管理

默认：所有接口都要传 access token

#### 8\.2\.1 创建自动化

- URL: `/iot-smart/api/v1/smart/linkage/create`

- 说明:  新建自动化

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|linkageName|自动化名称|String|true||
|type|联动类型<br>|int<br>||0：表示普通联动<br>1: 表示语音创建的自动化<br>2：个性化说法联动<br>3: 安防联动|
|mode|联动模式|int||语音自动化模式|
|pic|图标样式|int|true||
|voiceSwitch|口令开关|int||0\-开；1\-关|
|conditionList|条件列表|List\<Condition\>|||
|actionList|执行动作列表|List\<Action\>|||

##### ******Condition**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|linkageType<br>|条件类型<br>|int<br>|true|1：定时触发<br>2：家庭位置（地理位置）<br>3：语音触发 （个性化说法）<br>4：生效时间触发 \(时间范围\)<br>5：日出日落；节假日/工作日（宽泛时间）<br>11：物模型设备状态来触发<br>对应着不同的conditionConfig配置|
|deviceId|条件关联的设备id|String|false||
|uid|mixpad的uid|String|false||
|conditionConfig<br>|条件规则引擎|String|true<br>|JSON格式，将原来设计中的condition,authorizedId,properties,statusType,value,keyNo,keyAction等整合重构|
|priorityLevel|优先级|int|true|越小优先级越高|
|priorityLevel|运算关系|String|true|or或and，同个优先级的关系保持一致|

###### ******condition****Config**

1. **设备物模型 linkageType=****11**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|op|取值范围固定，包括： =, \>,\<,\>=,\<=,in,notIn,match|String|true||
|key|属性名称, 用'\.'表示多级map结构， 如事件名称key='event\.name', 如随屏幻彩灯带属性报告中的开关状态属性key='properties\.onoff\.status'|String<br>|true<br>||
|value|目标属性值（如为数字需转 String ） , 如果操作类型 op 为 " in " 或 " notIn " ，那么 value 为数组类型的字符串 ; 如果操作类型 op 为 " match " ，那么 value 为正则表达式; value 支持 $\{now\} 表达式，表示当前时间 , 单位为秒|String<br>|true||
|mask<br>|实际属性值掩码，只支持数值类型，且为整数的value；如果mask有值， 则实际属性值与mask按位与之后且右移X位（X值为mask二进制低位连续0的个数），再和value字段比对; 如mask=0x00f0, 实际属性值为32，op为"="， value="3"，那么计算方法为判断（0x00f0 \& 32） \>\> 4 == 3 是否为true|Integer<br>|false|16机制只是方便阅读理解，实际值还是传10进制的int<br>|
|offSet|当 value 的类型为number时， 如果该值非空，则该值表示 value 字段的偏移量，类型和单位都同 value 表示的值，如 value=$\{now\}, offset=\-300, 则表示需匹配为当前时间减去 300 秒|Integer<br>|false|当前只支持整数的偏移|
|~~opType~~<br>|~~值为 "normal" \(正常，默认不带\); "jump" \(跳变时必带\)~~<br>~~当op为=, \>,\<,\>=,\<=时，存在比如当热水量低于多少执行某个动作，需要有范围跳变的情况，opType需要填值为jump ，表示在某个值范围跳变。\<=30,则频繁上报29，不满足，需要从30以上到这个值~~|~~String~~|~~false~~<br>|端配置时不传，云默认所有属性触发，都要跳变；<br>跳变判断时间窗口7天，若7天之后才上报下一次属性，也不触发|

```JSON
{
    "properties":[{}],
    "Event":[{}],
    "duration":60 //持续时间，比如温度60s内都大于30度
}
```

2. 定时时间条件 linkageType=1

```JSON
{
    "hour": 14,
    "minute": 30,
    "weeks": [1,2,3]  //1-周日；2-周一； ... ；6-周五；7-周六
}
```



3. 生效时间条件 linkageType=4

```JSON
{
    "beginTime": 14,
    "beginMinute": 30,
    "endHour": 20,
    "endMinute": 30,
    "weeks": [1,2,3]
}
```



4. 日出日落 linkageType=5

```JSON
{
  "value": "sunrise/sunset/hodiday/workday"
 }
```



5. 地理条件\(离家、回家\) linkageType = 2

```JSON
{
  "value": "leaveHome/backHome",
  "identifier":["idetifier1","idetifier1"]
  "userId":"账号的userId"
  "duration":60
}
```

6. 个性化说法 linkageType = 3

```JSON
{
  "value": "我回家了",
  "valueType": "voice",
}
```



##### **Action**

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|itemType|任务类型|int|true|1\-设备 2\-场景 3\-自动化 4\-组 11\-音乐 12\-语音播报 21\-布防撤防 22\-通知|
|itemId|非设备任务时的ID|String|false|组ID，自动化ID或场景ID|
|outPut<br>|执行的动作配置<br>|String|true|JSON格式，将原来设计中的actionName,order,value1\~4,freq,pluseNum,pluseData,themeId,properties等整合重构|
|delayTime|动作延迟时长|int|true|单位秒，0代表立即执行|

###### outPut

1. 设备

```JSON
{
  "properties": {"Power":false,"Brightness":100},
}
```

2. 自动化

```JSON
{
  "action": " on/off",
}
```

3. 音乐

```JSON
{
  "uid":"mixPadUID",
  "action":"play/stop/songList/like/local",
  "songListId":"瑜伽/晚餐" //action为 songList 需要
  "songIds":["1"],
  "volume":100,
}
```

4. 语音播报

```JSON
{
  "uid":"mixpad uid",
  "tts":"播报的内容"，
}
```

5. 布撤防

```JSON
{
  "action":"outside security/inside security/cancel security"
}
```

6. 通知

```JSON
{
  "userIdList":[ "91a4d9ea94a741ddaa77f5b43d69d671",  
           "z198e55eb64244e58d54aadeaff42e0a"],
  "content":"情景已启用"
}
```





Request Body:

```SQL
{
  "familyId": "987984565648",
  "linkageName": "自动化1",
  "type": 1,
  "mode": 1,
  "pic": 0,
  "conditionList": [
    {
      "linkageType": 1,
      "deviceId": "23873dskjhd",
      "uid": "937498759854894",
      "conditionConfig": "{\"operator\":\"gt\",\"value\":\"26\",\"attribute\":\"temperature\",\"sustain_sec\": 300}",
      "priorityLevel": 0,
      "conditionRelation": "or"
    },
    {
      "linkageType": 2,
      "deviceId": "23873dskjhd",
      "uid": "937498759854894",
      "conditionConfig": "{\"schedule_type\": \"cron\",\"cron_expression\": \"0 8 * * 1-5\",\"timezone\": \"Asia/Shanghai\"}",
      "priorityLevel": 0,
      "conditionRelation": "or"
    }
  ],
  "actionList": [
    {
      "itemType": 1,
      "itemId": "6546546456654645",
      "outPut": "{\"order\": \"set property\",\"properties\": {\"switch\":\"on\"}}",
      "delayTime": 0
    }
  ]
}
```

Response Body:

```SQL
{
    "code": 0,
    "msg": "success",
    "data": {
        "familyId": "987984565648",
        "linkageId": "2059204528854949889",
        "linkageName": "自动化1",
        "type": 1,
        "mode": 1,
        "pic": 0,
        "isPause": 0,
        "source": 2,
        "voiceSwitch": 1,
        "createTime": 1779787592516,
        "updateTime": 1779787592516,
        "delFlag": 0,
        "conditionList": [
            {
                "linkageConditionId": "2059204528984973314",
                "linkageType": 1,
                "deviceId": "23873dskjhd",
                "uid": "937498759854894",
                "conditionConfig": "{\"operator\":\"gt\",\"value\":\"26\",\"attribute\":\"temperature\",\"sustain_sec\": 300}",
                "priorityLevel": 0,
                "conditionRelation": "or",
                "createTime": 1779787592540,
                "updateTime": 1779787592540,
                "delFlag": 0
            },
            {
                "linkageConditionId": "2059204529047887874",
                "linkageType": 2,
                "deviceId": "23873dskjhd",
                "uid": "937498759854894",
                "conditionConfig": "{\"schedule_type\": \"cron\",\"cron_expression\": \"0 8 * * 1-5\",\"timezone\": \"Asia/Shanghai\"}",
                "priorityLevel": 0,
                "conditionRelation": "or",
                "createTime": 1779787592565,
                "updateTime": 1779787592565,
                "delFlag": 0
            }
        ],
        "actionList": [
            {
                "linkageOutputId": "2059204529182105601",
                "linkageId":"",
                "itemType": 1,
                "itemId": "6546546456654645",
                "outPut": "{\"order\": \"set property\",\"properties\": {\"switch\":\"on\"}}",
                "delayTime": 0,
                "createTime": 1779787592588,
                "updateTime": 1779787592588,
                "delFlag": 0
            }
        ]
    }
}
```



#### 8\.2\.2 编辑自动化

- URL: `/iot-smart/api/v1/smart/linkage/update`

- 说明:  编辑/设置自动化

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|linkageId|自动化id|String|true||
|linkageName|自动化名称|String|true||
|uid|Mixpad的uid|String|||
|pic|图标样式|int|||
|voiceSwitch|口令开关|int||0\-开；1\-关|
|conditionAddList|添加的条件列表||||
|conditionModifyList|更改的条件列表||||
|conditionDeleteList|删除的条件列表||||
|actionAddList|添加的任务列表||||
|actionModifyList|更改的任务列表||||
|actionDeleteList|删除的任务列表||||

Request Body:

```SQL
{
  "linkageId": "4654654654",
  "familyId": "987984565648",
  "linkageName": "自动化1",
  "type": 1,
  "mode": 1,
  "pic": 0,
  "voiceSwitch": 0,
  "conditionAddList": [
    {
      "linkageType": 1,
      "deviceId": "23873dskjhd",
      "uid": "937498759854894",
      "conditionConfig": "{\"operator\":\"gt\",\"value\":\"26\",\"attribute\":\"temperature\",\"sustain_sec\": 300}",
      "priorityLevel": 0,
      "conditionRelation": "or"
    }
  ],
  "conditionDeleteList": [
    {
      "linkageConditionId": "6546541616541"
    }
  ],
  "conditionModifyList": [
    {
      "linkageConditionId": "6546541616546",
      "conditionConfig": "{\"schedule_type\": \"cron\",\"cron_expression\": \"0 9 * * 1-5\",\"timezone\": \"Asia/Shanghai\"}",
      "priorityLevel": 0,
      "conditionRelation": "or"
    }
  ],
  "actionAddList": [
    {
      "itemType": 1,
      "itemId": "6546546456654645",
      "outPut": "{\"order\": \"set property\",\"properties\": {\"switch\":\"on\"}}",
      "delayTime": 0
    }
  ],
  "actionDeleteList": [
    {
      "linkageOutputId": "6546541616540"
    }
  ],
  "actionModifyList": [
    {
      "linkageOutputId": "6546541616546",
      "outPut": "{\"order\": \"set property\",\"properties\": {\"switch\":\"off\"}}",
      "delayTime": 30
    }
  ]
}
```

Response Body

```SQL
{
    "code": 0,
    "msg": "success",
    "data": {
        "familyId": "987984565648",
        "linkageId": "2059204528854949889",
        "linkageName": "自动化1",
        "type": 1,
        "mode": 1,
        "pic": 0,
        "isPause": 0,
        "source": 2,
        "voiceSwitch": 1,
        "createTime": 1779787592516,
        "updateTime": 1779787592516,
        "delFlag": 0,
        "conditionList": [
            {
                "linkageConditionId": "2059204528984973314",
                "linkageType": 1,
                "deviceId": "23873dskjhd",
                "uid": "937498759854894",
                "conditionConfig": "{\"operator\":\"gt\",\"value\":\"26\",\"attribute\":\"temperature\",\"sustain_sec\": 300}",
                "priorityLevel": 0,
                "conditionRelation": "or",
                "createTime": 1779787592540,
                "updateTime": 1779787592540,
                "delFlag": 0
            },
            {
                "linkageConditionId": "2059204529047887874",
                "linkageType": 2,
                "deviceId": "23873dskjhd",
                "uid": "937498759854894",
                "conditionConfig": "{\"schedule_type\": \"cron\",\"cron_expression\": \"0 8 * * 1-5\",\"timezone\": \"Asia/Shanghai\"}",
                "priorityLevel": 0,
                "conditionRelation": "or",
                "createTime": 1779787592565,
                "updateTime": 1779787592565,
                "delFlag": 0
            }
        ],
        "actionList": [
            {
                "linkageOutputId": "2059204529182105601",
                "itemType": 1,
                "itemId": "6546546456654645",
                "command": "{\"order\": \"set property\",\"properties\": {\"switch\":\"on\"}}",
                "delayTime": 0,
                "createTime": 1779787592588,
                "updateTime": 1779787592588,
                "delFlag": 0
            }
        ]
    }
}
```



#### 8\.2\.3 删除自动化

- URL: `/iot-smart/api/v1/smart/linkage/delete`

- 说明:  编辑自动化

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|linkageId|自动化id|String|true||

Request Body:

```JSON
{
  "familyId": "987984565648",
  "linkageId": "4654654654"
}
```



#### 8\.2\.4 激活自动化

- URL: `/iot-smart/api/v1/smart/linkage/active`

- 说明:  激活自动化；注：目前还没有设备控制能力，无法真正激活自动化

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|linkageId|自动化id|String|true||
|isPause|启用标识|int|true|0\-激活；1\-停用|

Request Body:

```JSON
{
  "familyId": "987984565648",
  "linkageId": "4654654654",
  "isPause": 0
}
```



#### 8\.2\.5 测试自动化

- URL: `/iot-smart/api/v1/smart/linkage/test`

- 说明:  测试执行自动化的动作列表；目前无法实现



#### 8\.2\.6 查询自动化列表

- URL: `/iot-smart/api/v1/smart/linkage/list`

- 说明:  查询家庭自动化列表

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||

Request Body:

```JSON
{
  "familyId": "987984565648"
}
```

Response Body:

```JSON
[
  {
    "familyId": "987984565648",
    "linkageId": "4654654654",
    "linkageName": "自动化1",
    "type": 1,
    "mode": 1,
    "pic": 0,
    "isPause": 0,
    "voiceSwitch": 0,
    "showIndex": 1,
    "createTime": 1778832790000,
    "updateTime": 1778832790000,
    "delFlag": 0
  }
]
```



#### 8\.2\.7 查询自动化详情

- URL: `/iot-smart/api/v1/smart/linkage/detail`

- 说明:  查询自动化详情

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|linkageId|自动化id||||

Request Body:

```JSON
{
  "familyId": "987984565648",
  "linkageId": "4654654654"
}
```

Response Body:

```SQL
{
    "code": 0,
    "msg": "success",
    "data": {
        "familyId": "987984565648",
        "linkageId": "2059204528854949889",
        "linkageName": "自动化1",
        "type": 1,
        "mode": 1,
        "pic": 0,
        "isPause": 0,
        "source": 2,
        "voiceSwitch": 1,
        "createTime": 1779787592516,
        "updateTime": 1779787592516,
        "delFlag": 0,
        "conditionList": [
            {
                "linkageConditionId": "2059204528984973314",
                "linkageType": 1,
                "deviceId": "23873dskjhd",
                "uid": "937498759854894",
                "conditionConfig": "{\"operator\":\"gt\",\"value\":\"26\",\"attribute\":\"temperature\",\"sustain_sec\": 300}",
                "priorityLevel": 0,
                "conditionRelation": "or",
                "createTime": 1779787592540,
                "updateTime": 1779787592540,
                "delFlag": 0
            },
            {
                "linkageConditionId": "2059204529047887874",
                "linkageType": 2,
                "deviceId": "23873dskjhd",
                "uid": "937498759854894",
                "conditionConfig": "{\"schedule_type\": \"cron\",\"cron_expression\": \"0 8 * * 1-5\",\"timezone\": \"Asia/Shanghai\"}",
                "priorityLevel": 0,
                "conditionRelation": "or",
                "createTime": 1779787592565,
                "updateTime": 1779787592565,
                "delFlag": 0
            }
        ],
        "actionList": [
            {
                "linkageOutputId": "2059204529182105601",
                "itemType": 1,
                "itemId": "6546546456654645",
                "outPut": "{\"order\": \"set property\",\"properties\": {\"switch\":\"on\"}}",
                "delayTime": 0,
                "createTime": 1779787592588,
                "updateTime": 1779787592588,
                "delFlag": 0
            }
        ]
    }
}
```

### 8\.3 回家离家上报

#### 8\.3\.1 离家上报

- URL: `/iot-schedule/api/v1/smart/leave/home`

- 说明:  离家

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|identifier|离家手机标识|String|true||

Request Body:

```JSON
{
  "familyId": "145665665",
  "identifier": "64646456989"
}
```

Response Body:

```JSON
{
  "code": 0,
  "msg": "操作成功"
}
```

#### 8\.3\.2 回家上报

- URL: `/iot-schedule/api/v1/smart/arrive/home`

- 说明:  回家上报

|参数名称|说明|类型|是否必传|schema|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|identifier|离家手机标识|String|true||

Request Body:

```JSON
{
  "familyId": "145665665",
  "identifier": "64646456989"
}
```

Response Body:

```JSON
{
  "code": 0,
  "msg": "操作成功"
}
```





## 9、设备定时模块\-\-\-\-\(iot\-smart\)    \(URL统一前缀`/iot-smart`\)

### 9\.1、添加设备定时

- URL: `/api/v1/smart/timing/create`

- 说明:  创建设备定时

|参数名称|说明|类型|是否必传|备注|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|uid|uid|String|false|网关 id|
|businessIdType<br>|业务id类型\(device:设备,group:设备组,scenev:情景,safety:安防\)|String<br>|true<br>||
|businessId|业务ID|String|true||
|properties|控制指令JSON|String|true||
|timeType<br>|定时类型 \(recurring: 周期性、once:一次性、holiday:节假日,workday:工作日\)|String|true<br>||
|dateText|年月日时间字符串 \(yyyy\-mm\-dd\)|String<br>|false|指定日期一次性定时必填|
|timeText|时分秒时间字符串 \(hh:mm:ss\)|String<br>|true||
|week|星期有效位, 逗号拼接 \(1,3,5\)|String|false|周期性定时必填|
|businessType|0 普通定时<br>1 模式定时<br>2 小方预约<br>7 日出<br>8 日落|String|false<br>|以前的字段 \(考虑是否需要\)<br>|

Request Body:

```JSON
{
  "familyId": "FAM20250801001",
  "uid": "U100869922",
  "businessIdType": "device",
  "businessId": "w-xxxxxxxx"
  "properties": "{\"mode\":\"sleep\",\"temp\":26}",
  "timeType": "recurring",
  "timeText": "22:00:00",
  "week": "1,2,3,4,5,6,7",
  "businessType": "0"
}
```

Response Body

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": {
      "id" : "雪花id",
      "familyId": "FAM20250801001",
      "uid": "U100869922",
      "businessIdType": "device",
      "businessId": "w-xxxxxxxx"
      "properties": "{\"mode\":\"sleep\",\"temp\":26}",
      "timeType": "recurring",
      "timeText": "22:00:00",
      "week": "1,2,3,4,5,6,7",
      "businessType": "0"
    }
}
```

### 9\.2、获取设备定时列表

- URL: `/api/v1/smart/timing/list`

- 说明:  获取设备定时

|参数名称|说明|类型|是否必传|备注|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|businessIdType<br>|业务id类型\(device:设备,group:设备组,scenev:情景,safety:安防\)|String<br>|true<br>||
|businessId|业务ID|String|true||

Request Body:

```JSON
{
  "familyId": "FAM20250801001",
  "businessIdType": "device",
  "businessId": "w-xxxxxxxx"
}
```

Response Body

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data":  [{
          "familyId": "FAM20250801001",
          "uid": "U100869922",
          "businessIdType": "device",
          "businessId": "w-xxxxxxxx"
          "properties": "{\"mode\":\"sleep\",\"temp\":26}",
          "timeType": "recurring",
          "timeText": "22:00:00",
          "week": "1,2,3,4,5,6,7",
          "businessType": "0"
      }]
}
```

### 9\.3、关闭/打开设备定时

- URL: `/api/v1/smart/timing/switch`

- 说明:  关闭/打开设备定时

|参数名称|说明|类型|是否必传|备注|
|---|---|---|---|---|
|familyId|家庭id|String|true||
|id|定时雪花主键|int|true||
|switch|开或者关闭 \(on/off\)|String|true|<br>|

Request Body:

```JSON
{
  "familyId": "FAM20250801001",
  "businessIdType": "device",
  "businessId": "w-xxxxxxxx"
  "switch": "off"
}
```

Response Body

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": {}
}
```

### 9\.4、更新设备定时

- URL: `/api/v1/smart/timing/update`

- 说明:  更新设备定时

|参数名称|说明|类型|是否必传|备注|
|---|---|---|---|---|
|id|定时雪花主键|int|true||
|familyId|家庭id|String|true||
|properties|控制指令JSON|String|false||
|timeType<br>|定时类型 \(recurring: 周期性、once:一次性、holiday:节假日,workday:工作日\)|String<br>|false<br>||
|dateText|年月日时间字符串 \(yyyy\-mm\-dd\)|String|false|指定日期一次性定时必填|
|timeText|时分秒时间字符串 \(hh:mm:ss\)|String<br>|false||
|week|星期有效位, 逗号拼接 \(1,3,5\)|String|false|周期性定时必填|

> PS:  上述非必需项, 最少需要一个有值才去调接口
> 
> 

Request Body:

```JSON
{
  "familyId": "FAM20250801001",
  "id": "w-xxxxxxxx"
  "properties": "{\"mode\":\"sleep\",\"temp\":26}",
  "timeType": "recurring",
  "timeText": "22:00:00",
  "week": "1,2,3,4,5,6,7",
  "businessType": "0"
}
```

Response Body

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": {"id": xxxxxxx}
}
```

### 9\.5、删除设备定时

- URL: `/api/v1/smart/timing/delete`

- 说明:  删除设备定时

|参数名称|说明|类型|是否必传|备注|
|---|---|---|---|---|
|id|定时雪花主键|int|true||
|familyId|家庭id|String|true||

Request Body:

```JSON
{
  "familyId": "FAM20250801001",
  "id": "w-xxxxxxxx"
}
```

Response Body

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": {}
}
```









## 10、4G能耗统计\-\-\-\-\(iot\-stats\)    \(URL统一前缀`/iot-stats`\)

### 10\.1、查询今日电量

- URL: `/api/v1/energy/today/query`

- 说明:  查询今日电量



|参数名称|类型|必填|说明|
|---|---|---|---|
|uid|String|是|MixPad uuid|
|deviceId|String|是|热泵主机设备Id|
|mac|String|是|热泵主机设备mac|
|todayEnergy|double|否|今日功耗，精确到0\.01kwh，传了之后以这个值计算当前功耗排名|
|type|int|否|0或空：查询今日耗电<br>1：查询今日发电数据|
|requestId|String|是|每次请求id，方便查询日志|



|名称|类型|必填|说明|
|---|---|---|---|
|code|int|是|返回状态码（0：成功，1：失败）|
|msg|String|否|错误原因|
|data|struct|是||
|data\.todayEnergy|double|是|今日功耗 单位kwh|
|data\.todayEnergySort|int<br>|是|今日功耗排行，格式：百分比，精确到千分位。比如：5000表示50%。<br>|
|data\.todayEnergyCost|int|是|今日功耗折算的费用，单位分|





### 10\.2、查询耗电统计

- URL: `/api/v1/energy/queryLatest`

- 说明:  查询今日电量



请求:

reqData

|名称|类型|必填|说明|
|---|---|---|---|
|uid|String|是|MixPad uuid|
|deviceId|String|是|热泵主机设备Id|
|mac|String|是|热泵主机设备mac|
|energyCycleType<br>|int|是|功耗周期<br>0：天<br>1：周<br>2：月|
|energyCycle<br>|int<br>|是|功耗周期，查询最近周期数量，最大不超过 50 条\(TODO 待定\)<br>例子：<br>energyCycleType=0 时，填7，今天日期为 2023\-12\-13，则查询 2023\-12\-07～2023\-12\-13段的数据<br>energyCycleType=3 时，填12，今天日期为 2023\-12，则查询 2023\-12～2023\-01段的数据<br>中间的日期可能缺少数据，返回的数据数量可能小于查询值。<br>|
|requestId|String|是|请求id,32内随机字符串|


返回:

|名称|类型|必填|说明|
|---|---|---|---|
|code|int|是|返回状态码（0：成功，1：失败）|
|msg|String|否|错误原因|
|data|struct|是||
|data\.energyList<br>|energyList|否|功耗列表|

energyList结构：

|名称|类型|必填|说明|
|---|---|---|---|
|energy|double|是|功耗,  单位kwh|
|day|string|否|日期，格式：2016\-06\-16。当energyCycleType=0 和 1 时有效|
|month|string|否|月份，格式：2016\-06。当energyCycleType=2 时有效|
|type|int|是|0 耗电 ，1发电 （新增）|

## 11、按键绑定模块\-\-\-\-\(iot\-smart\)    \(URL统一前缀`/iot-smart`\)

### 11\.1、新增按键绑定

- URL: `/api/v1/smart/remote/key/bind/batchCreate`

- 说明: 新增遥控按键绑定

|参数名称|说明|类型|是否必传|备注|
|---|---|---|---|---|
|uid|网关UID|String|true||
|deviceId|设备ID|String|true|按键设备ID|
|keyEventType|按键事件|String|true|"single"/"double"/"long"/"longRelease"|
|keyNo|遥控器的按键编号|int|true||
|businessIdType<br>|业务id类型\(device:设备,group:设备组,scene:情景,safety:安防\)|String|true||
|businessId|业务ID|String|true||
|outPut|执行的动作JSON|String|true||



Request Body:



```JSON
{
  "bindList": [
    {
      "uid": "U100869922",
      "deviceId": "w-key-xxxxxxxx",
      "keyEventType": "single",
      "keyNo": 1,
      "businessIdType": "device",
      "businessId": "w-light-xxxxxxxx",
      "outPut": "{\"properties\": {\"Power\":false,\"Brightness\":100}}"
    }
  ]
}
```



Response Body



```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": [{
    "id": "1890000000000000001",
    "uid": "U100869922",
    "deviceId": "w-key-xxxxxxxx",
    "keyNo": 1,
    "businessIdType": "device",
    "businessId": "w-light-xxxxxxxx",
    "outPut": "{\"OnOff\":1}"
  }]
}
```



### 11\.2、修改按键绑定



- URL: `/api/v1/smart/remote/key/bind/batchUpdate`

- 说明: 修改遥控按键绑定

    

|参数名称|说明|类型|是否必传|备注|
|---|---|---|---|---|
|id|按键绑定雪花主键|String|true||
|keyNo|遥控器的按键编号|int|false||
|keyEventType|按键事件|String|false<br>|"events": \[      <br>"single",      "double",      "long",      "longRelease"   <br>\]|
|businessIdType|业务id类型\(device:设备,group:设备组,scene:情景,safety:安防\)|String|false||
|businessId|业务ID|String|false||
|outPut|执行的动作JSON|String|false||



> PS: 上述非必需项, 最少需要一个有值才去调接口
> 
> 



Request Body:

```JSON
{
  "bindList": [
   {
  "id": "1890000000000000001",
  "keyNo": 2,
  "keyEventType":"single",
  "businessIdType": "scene",
  "businessId": "scene-xxxxxxxx",
  "outPut": "{\"sceneId\":\"scene-xxxxxxxx\"}"
}
  ]
}
```

Response Body

```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": [{
    "id": "1890000000000000001"
  }]
}
```



### 11\.3、删除按键绑定



- URL: `/api/v1/smart/remote/key/bind/batchDelete`

- 说明: 删除遥控按键绑定

    

|参数名称|说明|类型|是否必传|备注|
|---|---|---|---|---|
|id|按键绑定雪花主键|String|true||



Request Body:



```JSON
{
  "ids": ["1890000000000000001"]
}
```



Response Body



```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": {}
}
```



### 11\.4、根据deviceId批量查询按键绑定



- URL: `/api/v1/smart/remote/key/bind/list`

- 说明: 根据设备ID批量查询遥控按键绑定

    

|参数名称|说明|类型|是否必传|备注|
|---|---|---|---|---|
|deviceIds|设备ID列表|Array\<String\>|true|最多50个|



Request Body:



```JSON
{
  "deviceIds": [
    "w-key-xxxxxxxx",
    "w-key-yyyyyyyy"
  ]
}
```



Response Body



```JSON
{
  "code": 0,
  "msg": "操作成功",
  "data": [
    {
      "deviceId": "w-key-xxxxxxxx",
      "bindList": [
        {
          "id": "1890000000000000001",
          "uid": "U100869922",
          "deviceId": "w-key-xxxxxxxx",
          "keyNo": 1,
          "keyEventType": 1,
          "businessIdType": "device",
          "businessId": "w-light-xxxxxxxx",
          "outPut": "{\"OnOff\":1}",
          "createAt": "2026-06-16 10:00:00.000",
          "updateAt": "2026-06-16 10:00:00.000"
        }
      ]
    },
    {
      "deviceId": "w-key-yyyyyyyy",
      "bindList": []
    }
  ]
}
```







---



## **12、网关设备权限模块\-\-\-\-\(iot\-device\) \(URL统一前缀****`/iot-device`****\)**

### **12\.1、新增权限**

- URL: `/api/v1/device/authority/add`

- 说明: 为指定网关主机新增单条设备权限

Request Body:

```JSON
{
  "familyId": "45lkj355123****",
  "deviceId": "gateway_001",
  "uid": "user_001",
  "objId": "device_001",
  "authorityType": 1
}
```

Response Body

```JSON
{
  "code": 0,
  "msg": "success",
  "data": {
    "authorityId": "authority_001",
    "familyId": "45lkj355123****",
    "deviceId": "gateway_001",
    "uid": "user_001",
    "objId": "device_001",
    "authorityType": 1,
    "createTime": 1779193674445,
    "updateTime": 1779193674445,
    "delFlag": 0
  }
}
```

### **12\.2、批量新增、修改或删除权限**

- URL: `/api/v1/device/authority/batch/save`

- 说明: 批量保存设备权限; `authorityId` 为空时新增, `authorityId` 不为空且 `delFlag` 不为 1 时修改, `delFlag` 为 1 时删除

Request Body:

```JSON
{
  "familyId": "45lkj355123****",
  "deviceId": "gateway_001",
  "uid": "user_001",
  "authorityList": [
    {
      "objId": "device_001",
      "authorityType": 1
    },
    {
      "authorityId": "authority_002",
      "objId": "room_001",
      "authorityType": 0
    },
    {
      "authorityId": "authority_003",
      "delFlag": 1
    }
  ]
}
```

Response Body

```JSON
{
  "code": 0,
  "msg": "success",
  "data": [
    {
      "authorityId": "authority_001",
      "familyId": "45lkj355123****",
      "deviceId": "gateway_001",
      "uid": "user_001",
      "objId": "device_001",
      "authorityType": 1,
      "createTime": 1779193674445,
      "updateTime": 1779193674445,
      "delFlag": 0
    },
    {
      "authorityId": "authority_002",
      "familyId": "45lkj355123****",
      "deviceId": "gateway_001",
      "uid": "user_001",
      "objId": "room_001",
      "authorityType": 0,
      "createTime": 1779193674441,
      "updateTime": 1779193674446,
      "delFlag": 0
    },
    {
      "authorityId": "authority_003",
      "familyId": "45lkj355123****",
      "deviceId": "gateway_001",
      "uid": "user_001",
      "objId": "scene_001",
      "authorityType": 2,
      "createTime": 1779193674442,
      "updateTime": 1779193674447,
      "delFlag": 1
    }
  ]
}
```

### **12\.3、删除权限**

- URL: `/api/v1/device/authority/delete`

- 说明: 根据权限ID删除单条设备权限

Request Body:

```JSON
{
  "authorityId": "authority_001"
}
```

Response Body

```JSON
{
  "code": 0,
  "msg": "success",
  "data": {
    "authorityId": "authority_001",
    "familyId": "45lkj355123****",
    "deviceId": "gateway_001",
    "uid": "user_001",
    "objId": "device_001",
    "authorityType": 1,
    "createTime": 1779193674445,
    "updateTime": 1779193674448,
    "delFlag": 1
  }
}
```

### **12\.4、按权限类型查询设备权限列表**

- URL: `/api/v1/device/authority/list`

- 说明: 按权限类型查询设备权限列表, 可通过家庭ID、网关主机deviceId、网关主机uid进一步过滤

Request Body:

```JSON
{
  "familyId": "45lkj355123****",
  "deviceId": "gateway_001",
  "uid": "user_001",
  "authorityType": 1
}
```

Response Body

```JSON
{
  "code": 0,
  "msg": "success",
  "data": {
    "authorities": [
      {
        "authorityId": "authority_001",
        "familyId": "45lkj355123****",
        "deviceId": "gateway_001",
        "uid": "user_001",
        "objId": "device_001",
        "authorityType": 1,
        "createTime": 1779193674445,
        "updateTime": 1779193674445,
        "delFlag": 0
      },
      {
        "authorityId": "authority_002",
        "familyId": "45lkj355123****",
        "deviceId": "gateway_001",
        "uid": "user_001",
        "objId": "device_002",
        "authorityType": 1,
        "createTime": 1779193674441,
        "updateTime": 1779193674446,
        "delFlag": 0
      }
    ],
    "total": 2
  }
}
```





---

# **4G模块暖通设备创建与绑定流程**

本文档按当前实现说明 4G 暖通设备初始化、面板绑定，以及面板与云端交互接口定义。涉及的核心实现：

## **术语**

## **总体流程**

```mermaid
sequenceDiagram
    autonumber
    participant APP as APP
    participant H5 as H5配置
    participant Cloud as 云端Server
    participant Model as 物模型服务
    participant DB as device表
    participant Bridge as MQTT Bridge
    participant Panel as 面板
    participant Base as 底壳
    participant HVAC as 4G/暖通设备

    APP->>Panel: 扫描面板二维码
    APP->>H5: 选择并提交暖通工程配置
    H5->>Cloud: POST /mixStation/config/push
    Cloud->>Cloud: 解析 payload.properties.projectConfig
    Cloud->>Model: initDevices(modelId, hvacOduCode, "", "zh-CN")
    Model-->>Cloud: 返回物模型端点实例
    Cloud->>DB: 删除同 modelId + mac + 设备类型的旧记录
    Cloud->>DB: 保存按工程配置裁剪后的暖通设备
    Cloud->>Cloud: 发送设备影子初始化和设备变更通知
    Cloud-->>H5: 返回配置下发结果

    Panel->>Base: 查询本机连接的内机地址和4G信息
    Base->>HVAC: 获取外机编码和内机地址
    HVAC-->>Base: 返回 hvacOduCode、hvacIduAddr
    Base-->>Panel: 返回 hvacOduCode、hvacIduAddr
    Panel->>Bridge: MQTT上报 /sys/{modelId}/{panelUid}/thing/hvac/panel/bind
    Bridge->>Cloud: POST /topic_bridge_hvac_panel_bind 后投递 MQ
    Cloud->>DB: 查询 modelId + hvacOduCode + hvacIduAddr 的孵化设备
    Cloud->>DB: 批量更新 uid=panelUid
    Cloud->>Cloud: 发送设备变更通知```

## **初始化流程**

### **触发入口**

H5 保存暖通工程配置时调用已有配置下发接口：

接口会先尝试根据工程配置初始化暖通设备，然后继续调用将配置下发到设备。初始化异常只记录日志，不阻断配置下发。

### **配置请求示例**

```JSON
{
  "modelId": "2000000891",
  "uid": "4g-module-uid",
  "payload": "{\"requestId\":\"1\",\"order\":\"set property\",\"properties\":{\"projectConfig\":{\"iduNum\":2,\"fhNum\":4,\"waterHeater\":1,\"zeroPump\":1,\"idus\":[{\"addr\":1,\"freshAir\":1,\"anion\":0,\"faVer\":\"新风款S350_AIRBOARD-XF\",\"coilModel\":34,\"bindFhAddr\":1,\"bindFhPort\":5},{\"addr\":3,\"freshAir\":0,\"anion\":0,\"faVer\":\"普通款S350_AIRBOARD\",\"coilModel\":51,\"bindFhAddr\":2,\"bindFhPort\":6}]}}}"
}
```

### **工程配置字段**

### **设备生成规则**

初始化先调用物模型服务：

```Java
deviceModelService.initDevices(modelId, hvacOduCode, "", "zh-CN")
```

再按设备类型从物模型端点中选择需要创建的设备，不能按 endpoint 固定判断。当前支持类型如下：

设备名称来自物模型 `deviceName`。空调、新风、地暖属于内机设备，同名多台时从第二台开始追加序号，例如 `空调`、`空调2`。

### 

保存前会删除旧设备记录：查询 `modelId + mac(hvacOduCode) + isDeleted=0`，并限制在本次将要创建的 `deviceType/subDeviceType` 范围内删除，之后批量保存新记录。



## **初始化数据示例**

以下示例来自集成测试配置：`modelId=2000000891`、`uid=4g-module-uid`、`hvacOduCode=4g-module-uid`、两台内机，其中内机 1 支持新风和地暖，内机 3 支持地暖。

## **面板与暖通设备绑定流程**

面板绑定不是通过 HTTP 直接调用设备服务，而是面板上报 MQTT，MQTT Bridge 转发到业务 MQ，`HvacPanelBindConsumer` 消费后调用孵化服务更新设备归属。

```mermaid
sequenceDiagram
    autonumber
    participant Panel as 面板
    participant Bridge as MQTT Bridge
    participant MQ as RabbitMQ
    participant Consumer as HvacPanelBindConsumer
    participant Service as HvacDeviceIncubationService
    participant DB as device表

    Panel->>Bridge: MQTT /sys/{modelId}/{panelUid}/thing/hvac/panel/bind
    Bridge->>Bridge: 匹配暖通面板绑定 topic
    Bridge->>MQ: exchange=mqtt_bridge_exchange_hvac_panel_bind, routing=mqtt_bridge_routing_hvac_panel_bind
    MQ->>Consumer: thing_hvac_panel_bind_queue
    Consumer->>Consumer: 解析 BridgeMsg.topic 和 BridgeMsg.payload
    Consumer->>Service: bindHvacDevicesToPanel(modelId, panelUid, hvacOduCode, hvacIduAddr)
    Service->>DB: 查询 modelId + hvacOduCode + hvacIduAddr + isDeleted=0
    Service->>DB: 按 deviceId 批量更新 uid=panelUid, syncVersion=当前时间
    Service->>Consumer: 返回绑定数量```

### **绑定匹配规则**

服务端按以下条件查询可绑定设备：

```Plain Text
modelId = 上报 modelId
hvacOduCode = payload.hvacOduCode
hvacIduAddr = payload.hvacIduAddr
isDeleted = 0
```

查到设备后，按 `deviceId in (...)` 批量更新：

```Plain Text
uid = panelUid
```

因此，同一个内机地址下的空调、新风、地暖，以及当前实现中 `hvacIduAddr` 同为该地址的热水器、热泵，会一起绑定到面板。更换面板时流程相同，新面板再次上报后会把匹配设备的 `uid` 更新为新面板 UID。

绑定完成后发送 `DEVICE_EVENT_SUBDEVICE_ADD` / `DEVICE` 设备变更通知，通知对象为面板 `panelUid`。当前绑定流程只更新 `uid` 和 `syncVersion`，不更新 `familyId`。

### **绑定前后数据示例**

面板 `panel-uid-1` 上报 `hvacOduCode=4g-module-uid`、`hvacIduAddr=1` 后，匹配 `hvacIduAddr=1` 的 5 个设备被绑定到该面板：

如果后续面板 `panel-uid-2` 上报同一 `hvacOduCode + hvacIduAddr`，上述 5 个设备的 `uid` 会从 `panel-uid-1` 更新为 `panel-uid-2`。

## **面板与云端交互接口定义**

### **暖通面板绑定**

数据上行。

- 请求Topic：`/sys/`${modelId}/$`{uid}/thing/hvac/panel/bind`

- 响应Topic：`/sys/`${modelId}/$`{uid}/thing/hvac/panel/bind_reply`

面板通过底壳获取当前连接的 4G 外机编码和内机地址后，主动向云端上报面板绑定关系。云端按 `modelId + hvacOduCode + hvacIduAddr` 查找已孵化设备，并将匹配设备的 `uid` 更新为 topic 中的面板 UID。

#### **交互流程**

```mermaid
sequenceDiagram
    autonumber
    participant Panel as 面板
    participant MQTT as 云端(mqtt)
    participant Biz as 业务系统
    participant DB as device表

    Panel->>Panel: 通过底壳获取 hvacOduCode 和 hvacIduAddr
    Panel->>MQTT: 发送面板绑定消息 /sys/${modelId}/${uid}/thing/hvac/panel/bind
    MQTT->>Biz: 透传面板绑定消息
    Biz->>DB: 查询 modelId + hvacOduCode + hvacIduAddr 的孵化设备
    Biz->>DB: 更新匹配设备 uid=面板UID
    alt 当设备上报显式设置 ack=1
    Biz-->>MQTT: 回复绑定处理结果
    MQTT-->>Panel: /sys/${modelId}/${uid}/thing/hvac/panel/bind_reply
    end```

#### **设备发送消息**

**Topic：**/sys/${modelId}/$\{uid\}/thing/hvac/panel/bind

Topic 参数：

请求数据：

```JSON
{
  "requestId": "45lkj355123****",
  "time": 1626197189600,
  "version": "1.0",
  "sys": {
    "ack": 1
  },
  "data": {
    "modelId": "2000000891",
    "hvacOduCode": "4g-module-uid",
    "hvacIduAddr": "1"
  }
}
```

参数说明：

#### **设备接收消息**

云端处理绑定上报后，默认不对消息进行响应，除非设备端在上报时显式指定 `sys.ack` 为 `1`。

**Topic：****`/sys/`**${modelId}/$**`{uid}/thing/hvac/panel/bind_reply`**

响应数据：

```JSON
{
  "requestId": "45lkj355123****",
  "time": 1626197189640,
  "code": 0,
  "msg": "success",
  "data": {
    "bindResult": {
      "modelId": "2000000891",
      "panelUid": "panel-uid-1",
      "hvacOduCode": "4g-module-uid",
      "hvacIduAddr": "1",
      "bindCount": 5
    },
    "devices": [
      {
        "deviceId": "device-water-heater-1",
        "deviceName": "热水器",
        "deviceType": "WaterHeater",
        "subDeviceType": "WaterHeater",
        "endpoint": 4,
        "shortAddr": "1",
        "hvacOduCode": "4g-module-uid",
        "hvacIduAddr": "1"
      },
      {
        "deviceId": "device-hvac-host-1",
        "deviceName": "热泵",
        "deviceType": "HvacHost",
        "subDeviceType": "HvacHost",
        "endpoint": 5,
        "shortAddr": "1",
        "hvacOduCode": "4g-module-uid",
        "hvacIduAddr": "1"
      },
      {
        "deviceId": "device-air-conditioner-1",
        "deviceName": "空调",
        "deviceType": "AirConditioner",
        "subDeviceType": "AirConditioner",
        "endpoint": 1,
        "shortAddr": "1",
        "hvacOduCode": "4g-module-uid",
        "hvacIduAddr": "1"
      },
      {
        "deviceId": "device-fresh-air-1",
        "deviceName": "新风",
        "deviceType": "FreshAir",
        "subDeviceType": "FreshAir",
        "endpoint": 3,
        "shortAddr": "1",
        "hvacOduCode": "4g-module-uid",
        "hvacIduAddr": "1"
      },
      {
        "deviceId": "device-floor-heating-1",
        "deviceName": "地暖",
        "deviceType": "FloorHeating",
        "subDeviceType": "FloorHeating",
        "endpoint": 2,
        "shortAddr": "1:5",
        "hvacOduCode": "4g-module-uid",
        "hvacIduAddr": "1"
      }
    ]
  }
}
```

响应参数说明：

推荐错误码：

### **Bridge 消息格式**

业务服务实际消费的是 MQTT Bridge 投递到 MQ 的包装消息，格式为 `BridgeMsg`：

```JSON
{
  "id": "bridge-request-id",
  "topic": "/sys/2000000891/panel-uid-1/thing/hvac/panel/bind",
  "payload": "{\"requestId\":\"45lkj355123****\",\"time\":1626197189600,\"version\":\"1.0\",\"sys\":{\"ack\":1},\"data\":{\"modelId\":\"2000000891\",\"hvacOduCode\":\"4g-module-uid\",\"hvacIduAddr\":\"1\"}}"
}
```

实现说明：`HvacPanelBindConsumer` 按通用 MQTT 格式解析 `BridgeMsg.payload.data`。当 `sys.ack=1` 时，云端通过通用 MQTT 回复通道向 `bind_reply` Topic 发送 `CommonRsp` 结构响应。

Bridge HTTP 和 MQ 定义：

绑定服务返回值为本次更新的设备数量。当前没有 MQTT reply topic，也不会向面板返回业务层成功/失败响应；面板侧需要按上行成功和后续设备同步结果判断。

