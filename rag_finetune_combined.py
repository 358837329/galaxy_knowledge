import os
import json
from typing import List, Dict, Optional
from sentence_transformers import SentenceTransformer, util
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline


class RAGSystem:
    def __init__(self, 
                 embedding_model_name: str = "BAAI/bge-m3",
                 llm_model_name: str = "Qwen/Qwen2.5-7B-Instruct",
                 device: str = "auto"):
        self.embedding_model = SentenceTransformer(embedding_model_name, device=device)
        self.tokenizer = AutoTokenizer.from_pretrained(llm_model_name)
        self.llm = AutoModelForCausalLM.from_pretrained(llm_model_name)
        self.generator = pipeline(
            "text-generation",
            model=self.llm,
            tokenizer=self.tokenizer,
            device=device,
            max_new_tokens=512,
            temperature=0.7,
            do_sample=True
        )
        self.document_embeddings = []
        self.documents = []
    
    def add_documents(self, documents: List[str]):
        self.documents.extend(documents)
        new_embeddings = self.embedding_model.encode(documents, convert_to_tensor=True)
        if len(self.document_embeddings) > 0:
            self.document_embeddings = util.vstack([self.document_embeddings, new_embeddings])
        else:
            self.document_embeddings = new_embeddings
    
    def retrieve(self, query: str, top_k: int = 3) -> List[str]:
        query_embedding = self.embedding_model.encode(query, convert_to_tensor=True)
        cos_scores = util.cos_sim(query_embedding, self.document_embeddings)[0]
        top_results = cos_scores.topk(k=min(top_k, len(self.documents)))
        retrieved_docs = []
        for score, idx in zip(top_results.values, top_results.indices):
            retrieved_docs.append(self.documents[idx])
        return retrieved_docs
    
    def build_prompt(self, query: str, retrieved_docs: List[str], style: str = "professional") -> str:
        style_instructions = {
            "professional": """
            请用专业、正式的语言回答问题。
            保持回答简洁明了，使用结构化的表达方式。
            避免口语化表达，使用恰当的专业术语。
            """,
            "friendly": """
            请用友好、亲切的语言回答问题。
            使用轻松的语气，就像在和朋友聊天一样。
            可以适当使用表情符号增加亲切感。
            """,
            "technical": """
            请用技术性的语言详细回答问题。
            提供代码示例、技术细节和实现方案。
            使用专业术语，并解释清楚技术原理。
            """,
            "humorous": """
            请用幽默、有趣的语言回答问题。
            使用比喻和生动的例子让回答更有趣。
            保持轻松愉快的语气。
            """
        }
        
        context = "\n\n".join([f"文档{i+1}：{doc}" for i, doc in enumerate(retrieved_docs)])
        
        prompt = f"""
你是一个专业的问答助手。

{style_instructions.get(style, style_instructions["professional"])}

参考资料：
{context}

请根据参考资料回答以下问题：

问题：{query}

要求：
1. 答案必须基于提供的参考资料
2. 如果参考资料中没有相关信息，请明确说明
3. 保持回答简洁，不超过300字
"""
        return prompt.strip()
    
    def generate(self, prompt: str) -> str:
        response = self.generator(prompt)[0]["generated_text"]
        response = response.replace(prompt, "").strip()
        return response
    
    def query(self, query: str, top_k: int = 3, style: str = "professional") -> Dict:
        retrieved_docs = self.retrieve(query, top_k)
        prompt = self.build_prompt(query, retrieved_docs, style)
        answer = self.generate(prompt)
        
        return {
            "query": query,
            "retrieved_docs": retrieved_docs,
            "prompt": prompt,
            "answer": answer,
            "style": style
        }


class FineTunedStyleAdapter:
    def __init__(self, style_model_name: Optional[str] = None):
        if style_model_name:
            self.style_tokenizer = AutoTokenizer.from_pretrained(style_model_name)
            self.style_model = AutoModelForCausalLM.from_pretrained(style_model_name)
            self.style_generator = pipeline(
                "text-generation",
                model=self.style_model,
                tokenizer=self.style_tokenizer,
                max_new_tokens=256,
                temperature=0.8,
                do_sample=True
            )
        else:
            self.style_generator = None
    
    def adapt_style(self, text: str, target_style: str) -> str:
        if not self.style_generator:
            return text
        
        style_prompt = f"""
将以下文本转换为{target_style}风格：

原始文本：{text}

转换后的文本：
"""
        response = self.style_generator(style_prompt)[0]["generated_text"]
        return response.replace(style_prompt, "").strip()


def demo():
    rag = RAGSystem()
    
    sample_docs = [
        "银河智能家居系统采用分布式架构设计，包含设备接入层、业务逻辑层和云端服务层。设备通过MQTT协议与云端通信，支持Wi-Fi、Zigbee、蓝牙等多种连接方式。",
        "OTSL（Open Thing Specification Language）是欧瑞博定义的物模型规范，用于描述智能设备的能力和属性。OTSL支持JSON格式的数据交互，并提供标准化的设备描述方法。",
        "设备绑定流程包括：设备发现、身份验证、密钥交换、注册登记四个步骤。系统采用X.509证书进行设备身份认证，确保通信安全。",
        "小欧管家是银河系统的语音助手，支持语音唤醒、自然语言理解和多轮对话。它可以控制智能家居设备、查询天气信息、播放音乐等。",
        "设备状态同步采用MQTT QoS 1级别，确保消息至少送达一次。系统还实现了心跳保活机制，用于检测设备在线状态。"
    ]
    
    rag.add_documents(sample_docs)
    
    queries = [
        "银河智能家居系统的架构是怎样的？",
        "什么是OTSL？",
        "设备绑定需要哪些步骤？"
    ]
    
    styles = ["professional", "friendly", "technical", "humorous"]
    
    print("=== RAG + 风格优化演示 ===\n")
    
    for query in queries:
        print(f"问题：{query}")
        print("-" * 50)
        
        for style in styles:
            result = rag.query(query, top_k=2, style=style)
            print(f"\n【{style}风格】")
            print(f"答案：{result['answer']}")
        
        print("\n" + "=" * 50 + "\n")


if __name__ == "__main__":
    demo()