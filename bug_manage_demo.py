from langgraph.graph import StateGraph, END
from typing import Literal, Dict, Any
from datetime import datetime
import random
import json
import os
from openai import OpenAI

# 初始化OpenAI客户端
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

class BugTicket:
    """BUG单类：表示一个完整的BUG工单"""
    def __init__(self, title, description, reporter):
        self.id = f"BUG-{random.randint(1000, 9999)}"  # 生成唯一ID
        self.title = title
        self.description = description
        self.reporter = reporter
        self.status = "新建"  # 状态：新建、已分配、处理中、待验证、已解决、已关闭、已拒绝
        self.assignee = None  # 当前处理人
        self.priority = "中"  # 优先级：低、中、高、紧急
        self.severity = "中"  # 严重程度：低、中、高、严重
        self.category = None  # BUG分类
        self.estimated_hours = None  # 预估修复时间
        self.risk_level = None  # 风险等级
        self.created_time = datetime.now()
        self.updated_time = datetime.now()
        self.comments = []  # 处理记录
        self.solution = None  # 解决方案
        self.verification_result = None  # 验证结果
        self.related_components = []  # 相关组件
        
    def add_comment(self, comment, author):
        """添加处理记录"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.comments.append(f"[{timestamp}] {author}: {comment}")
        self.updated_time = datetime.now()
        
    def update_status(self, new_status, comment=None, author="系统"):
        """更新状态并记录"""
        old_status = self.status
        self.status = new_status
        if comment:
            self.add_comment(f"状态变更: {old_status} → {new_status}。{comment}", author)
        else:
            self.add_comment(f"状态变更: {old_status} → {new_status}", author)
    
    def __str__(self):
        return f"{self.id}: {self.title} ({self.status})"

# 模拟角色
TEAM_MEMBERS = {
    "triage": [
        {"name": "张三", "expertise": ["前端", "后端", "数据库"], "workload": 2},
        {"name": "李四", "expertise": ["移动端", "API", "性能"], "workload": 1}
    ],
    "developers": [
        {"name": "王五", "expertise": ["前端", "JavaScript", "React"], "workload": 3, "seniority": "高级"},
        {"name": "赵六", "expertise": ["后端", "Python", "数据库"], "workload": 2, "seniority": "高级"},
        {"name": "钱七", "expertise": ["移动端", "Android", "iOS"], "workload": 1, "seniority": "中级"},
        {"name": "吴八", "expertise": ["前端", "Vue", "CSS"], "workload": 2, "seniority": "中级"},
        {"name": "郑九", "expertise": ["后端", "Java", "微服务"], "workload": 1, "seniority": "高级"}
    ],
    "testers": [
        {"name": "孙八", "expertise": ["功能测试", "自动化测试"], "workload": 2},
        {"name": "周九", "expertise": ["性能测试", "安全测试"], "workload": 1}
    ]
}

def call_llm(prompt, system_message=None, temperature=0.3):
    """调用智谱AI模型进行智能判断"""
    try:
        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})
        
        response = client.chat.completions.create(
            model="GLM-4.5",
            messages=messages,
            temperature=temperature,
            max_tokens=500
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"LLM调用失败: {e}")
        return None

def intelligent_triage_analysis(ticket):
    """智能分析BUG分类、优先级、严重程度等"""
    system_msg = """你是一个资深的软件测试工程师，负责对BUG单进行智能分析和分类。
请根据BUG描述，分析以下内容：
1. BUG的分类（前端、后端、数据库、移动端、API、性能、安全等）
2. 优先级（低、中、高、紧急）
3. 严重程度（低、中、高、严重）
4. 预估修复时间（小时）
5. 风险等级（低、中、高）
6. 相关影响组件

请以JSON格式返回分析结果。"""
    
    prompt = f"""
BUG标题：{ticket.title}
BUG描述：{ticket.description}
报告人：{ticket.reporter}

请分析这个BUG并返回JSON格式的结果，包含以下字段：
- category: BUG分类
- priority: 优先级
- severity: 严重程度  
- estimated_hours: 预估修复时间（数字）
- risk_level: 风险等级
- related_components: 相关组件列表
- analysis: 简要分析说明
"""
    
    response = call_llm(prompt, system_msg)
    if response:
        try:
            # 尝试解析JSON响应
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            else:
                json_str = response.strip()
            
            analysis_result = json.loads(json_str)
            return analysis_result
        except:
            # 如果JSON解析失败，使用基于规则的备选方案
            return rule_based_triage(ticket)
    else:
        return rule_based_triage(ticket)

def rule_based_triage(ticket):
    """基于规则的备选分类方案"""
    description_lower = ticket.description.lower()
    
    # 简单规则分类
    category = "其他"
    if any(word in description_lower for word in ["前端", "界面", "页面", "css", "javascript"]):
        category = "前端"
    elif any(word in description_lower for word in ["后端", "服务器", "api", "接口"]):
        category = "后端"
    elif any(word in description_lower for word in ["数据库", "sql", "数据"]):
        category = "数据库"
    elif any(word in description_lower for word in ["移动端", "手机", "app"]):
        category = "移动端"
    
    # 优先级判断
    if any(word in description_lower for word in ["崩溃", "无法启动", "数据丢失", "安全漏洞"]):
        priority = "紧急"
        severity = "严重"
        risk_level = "高"
        estimated_hours = 8
    elif any(word in description_lower for word in ["功能失效", "主要功能"]):
        priority = "高"
        severity = "高"
        risk_level = "中"
        estimated_hours = 4
    else:
        priority = "中"
        severity = "中"
        risk_level = "低"
        estimated_hours = 2
    
    return {
        "category": category,
        "priority": priority,
        "severity": severity,
        "estimated_hours": estimated_hours,
        "risk_level": risk_level,
        "related_components": [category],
        "analysis": "基于规则的分析"
    }

def intelligent_assignee_selection(role, ticket, previous_assignee=None):
    """智能分配处理人员"""
    if role == "developers":
        return intelligent_developer_assignment(ticket, previous_assignee)
    elif role == "testers":
        return intelligent_tester_assignment(ticket)
    else:
        # 对于其他角色，选择工作量最少的
        candidates = TEAM_MEMBERS[role]
        min_workload = min(member["workload"] for member in candidates)
        available_members = [m for m in candidates if m["workload"] == min_workload]
        return random.choice(available_members)["name"]

def intelligent_developer_assignment(ticket, previous_assignee=None):
    """智能分配开发人员"""
    system_msg = """你是一个技术经理，负责根据BUG的特点分配合适的开发人员。
请考虑以下因素：
1. 开发人员的技术专长
2. 当前工作负载
3. BUG的复杂度和优先级
4. 如果是重新分配，考虑是否需要更换开发人员"""
    
    developers_info = "\n".join([
        f"- {dev['name']}: 专长{dev['expertise']}, 级别{dev.get('seniority', '中级')}, 当前负载{dev['workload']}"
        for dev in TEAM_MEMBERS["developers"]
    ])
    
    prompt = f"""
BUG信息：
- 标题：{ticket.title}
- 分类：{ticket.category}
- 优先级：{ticket.priority}
- 严重程度：{ticket.severity}
- 预估修复时间：{ticket.estimated_hours}小时
- 相关组件：{ticket.related_components}

开发团队信息：
{developers_info}

{"此前由" + previous_assignee + "处理，但验证未通过，请考虑是否需要更换开发人员。" if previous_assignee else ""}

请选择最合适的开发人员，并简要说明理由。
返回格式：{{"assignee": "姓名", "reason": "分配理由"}}
"""
    
    response = call_llm(prompt, system_msg)
    if response:
        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            else:
                json_str = response.strip()
            
            assignment = json.loads(json_str)
            selected_developer = assignment["assignee"]
            
            # 验证选择是否在团队中
            valid_developers = [dev["name"] for dev in TEAM_MEMBERS["developers"]]
            if selected_developer in valid_developers:
                # 更新工作量
                for dev in TEAM_MEMBERS["developers"]:
                    if dev["name"] == selected_developer:
                        dev["workload"] += 1
                return selected_developer
        except:
            pass
    
    # 备选方案：基于专长匹配
    return rule_based_developer_assignment(ticket)

def rule_based_developer_assignment(ticket):
    """基于规则的开发人员分配"""
    # 按专长匹配
    matching_devs = []
    for dev in TEAM_MEMBERS["developers"]:
        if any(expertise in ticket.related_components for expertise in dev["expertise"]):
            matching_devs.append(dev)
    
    if not matching_devs:
        # 如果没有专长匹配，选择所有开发人员
        matching_devs = TEAM_MEMBERS["developers"]
    
    # 选择工作量最少的
    min_workload = min(dev["workload"] for dev in matching_devs)
    candidates = [dev for dev in matching_devs if dev["workload"] == min_workload]
    
    selected = random.choice(candidates)
    selected["workload"] += 1
    return selected["name"]

def intelligent_tester_assignment(ticket):
    """智能分配测试人员"""
    # 选择工作量最少的测试人员
    testers = TEAM_MEMBERS["testers"]
    min_workload = min(tester["workload"] for tester in testers)
    candidates = [tester for tester in testers if tester["workload"] == min_workload]
    
    selected = random.choice(candidates)
    selected["workload"] += 1
    return selected["name"]

def intelligent_solution_generation(ticket):
    """智能生成解决方案"""
    system_msg = """你是一个经验丰富的开发工程师，请针对以下BUG描述，提供一个合理的解决方案思路。"""
    
    prompt = f"""
BUG信息：
- 标题：{ticket.title}
- 详细描述：{ticket.description}
- 分类：{ticket.category}
- 相关组件：{ticket.related_components}

请提供：
1. 可能的根本原因分析
2. 解决方案思路
3. 需要注意的风险点

请以自然语言描述解决方案。
"""
    
    response = call_llm(prompt, system_msg, temperature=0.7)
    if response:
        return response
    else:
        # 备选方案
        solutions = [
            "修复了空指针异常",
            "优化了数据库查询性能",
            "修正了界面布局问题",
            "修复了权限验证逻辑",
            "解决了内存泄漏问题",
            "修复了并发处理问题",
            "更新了依赖库版本"
        ]
        return random.choice(solutions)

def intelligent_verification(ticket):
    """智能验证修复结果"""
    system_msg = """你是一个资深的测试工程师，负责验证BUG修复是否完整有效。"""
    
    prompt = f"""
原始BUG信息：
- 标题：{ticket.title}
- 描述：{ticket.description}

修复方案：
{ticket.solution}

请判断：
1. 修复是否解决了原始问题
2. 是否引入了新的风险
3. 验证建议

请返回JSON格式：
{{"result": "通过" 或 "不通过", "confidence": 置信度0-1, "comments": "验证评语", "risks": "风险说明"}}
"""
    
    response = call_llm(prompt, system_msg)
    if response:
        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            else:
                json_str = response.strip()
            
            verification = json.loads(json_str)
            return verification
        except:
            pass
    
    # 备选方案：85%通过率
    if random.random() < 0.85:
        return {
            "result": "通过",
            "confidence": 0.9,
            "comments": "修复完整，验证通过",
            "risks": "无显著风险"
        }
    else:
        return {
            "result": "不通过",
            "confidence": 0.7,
            "comments": "修复不完整，需要进一步处理",
            "risks": "可能存在未覆盖的场景"
        }

# 定义各个处理节点（节点函数）
def triage_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """分类节点：智能分析BUG并分配优先级"""
    ticket = state["ticket"]
    
    print(f"🔍 [{ticket.id}] 智能分类节点")
    
    # 智能分析BUG
    analysis_result = intelligent_triage_analysis(ticket)
    
    # 更新ticket信息
    ticket.category = analysis_result["category"]
    ticket.priority = analysis_result["priority"]
    ticket.severity = analysis_result["severity"]
    ticket.estimated_hours = analysis_result["estimated_hours"]
    ticket.risk_level = analysis_result["risk_level"]
    ticket.related_components = analysis_result["related_components"]
    
    # 分配分类人员
    triager = intelligent_assignee_selection("triage", ticket)
    ticket.assignee = triager
    
    ticket.update_status(
        "已分配", 
        f"智能分析完成。分类: {ticket.category}, 优先级: {ticket.priority}, "
        f"严重程度: {ticket.severity}, 预估工时: {ticket.estimated_hours}小时, "
        f"风险等级: {ticket.risk_level}, 分析: {analysis_result['analysis']}", 
        triager
    )
    
    # 根据风险等级决定下一步
    if ticket.risk_level == "高" and ticket.priority in ["紧急", "高"]:
        state["next_action"] = "assign_developer"
    else:
        state["next_action"] = "assign_developer"
    
    return state

def assign_developer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """分配开发人员节点"""
    ticket = state["ticket"]
    
    # 智能分配开发人员
    developer = intelligent_assignee_selection("developers", ticket)
    
    ticket.assignee = developer
    ticket.update_status(
        "处理中", 
        f"智能分配给开发人员: {developer}。专长匹配当前BUG分类", 
        "智能分配系统"
    )
    
    print(f"👨‍💻 [{ticket.id}] 智能分配开发人员 - {developer}")
    
    state["next_action"] = "develop_fix"
    return state

def development_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """开发修复节点"""
    ticket = state["ticket"]
    developer = ticket.assignee
    
    print(f"🔧 [{ticket.id}] 开发修复节点 - 处理人: {developer}")
    
    # 智能生成解决方案
    ticket.solution = intelligent_solution_generation(ticket)
    
    ticket.add_comment(f"已修复: {ticket.solution}", developer)
    ticket.update_status("待验证", "修复完成，等待测试验证", developer)
    
    state["next_action"] = "assign_tester"
    return state

def assign_tester_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """分配测试人员节点"""
    ticket = state["ticket"]
    tester = intelligent_assignee_selection("testers", ticket)
    
    ticket.assignee = tester
    ticket.update_status("待验证", f"智能分配给测试人员: {tester}", "智能分配系统")
    
    print(f"🧪 [{ticket.id}] 分配测试人员 - {tester}")
    
    state["next_action"] = "verify_fix"
    return state

def verification_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """验证节点：智能验证修复是否有效"""
    ticket = state["ticket"]
    tester = ticket.assignee
    
    print(f"✅ [{ticket.id}] 智能验证节点 - 处理人: {tester}")
    
    # 智能验证
    verification_result = intelligent_verification(ticket)
    
    ticket.verification_result = verification_result["result"]
    ticket.add_comment(
        f"验证{verification_result['result']}。置信度: {verification_result['confidence']}。"
        f"评语: {verification_result['comments']}。风险: {verification_result['risks']}", 
        tester
    )
    
    if verification_result["result"] == "通过":
        ticket.update_status("已解决", "智能验证通过", tester)
        state["next_action"] = "close_ticket"
    else:
        ticket.update_status(
            "处理中", 
            f"智能验证不通过: {verification_result['comments']}", 
            tester
        )
        state["next_action"] = "reassign_developer"
    
    return state

def reassign_developer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """重新分配开发人员节点（验证失败时）"""
    ticket = state["ticket"]
    previous_assignee = ticket.assignee
    
    # 智能重新分配开发人员
    developer = intelligent_assignee_selection("developers", ticket, previous_assignee)
    
    ticket.assignee = developer
    reassign_reason = "重新分配" if developer != previous_assignee else "继续由原开发人员处理"
    ticket.update_status("处理中", f"{reassign_reason}，需要进一步修复", "智能分配系统")
    
    print(f"🔄 [{ticket.id}] 重新分配开发人员 - {developer}")
    
    state["next_action"] = "develop_fix"
    return state

def close_ticket_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """关闭工单节点"""
    ticket = state["ticket"]
    
    ticket.update_status("已关闭", "BUG已智能解决并验证通过，工单关闭", "智能系统")
    
    print(f"🎉 [{ticket.id}] 关闭工单 - BUG智能解决完成!")
    
    state["next_action"] = "end"
    return state

def reject_ticket_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """拒绝工单节点（对于无效的BUG报告）"""
    ticket = state["ticket"]
    
    rejection_reasons = [
        "无法重现问题",
        "符合预期行为，不是BUG",
        "需求不明确",
        "重复工单"
    ]
    
    reason = random.choice(rejection_reasons)
    ticket.add_comment(f"工单被拒绝: {reason}", "系统")
    ticket.update_status("已拒绝", reason, "系统")
    
    print(f"❌ [{ticket.id}] 拒绝工单 - {reason}")
    
    state["next_action"] = "end"
    return state

# 路由决策函数
def route_decision(state: Dict[str, Any]) -> str:
    """决定下一步流程"""
    return state["next_action"]

# 构建BUG单流转
bug_workflow = StateGraph()

# 添加所有节点
bug_workflow.add_node("triage", triage_node)
bug_workflow.add_node("assign_developer", assign_developer_node)
bug_workflow.add_node("develop_fix", development_node)
bug_workflow.add_node("assign_tester", assign_tester_node)
bug_workflow.add_node("verify_fix", verification_node)
bug_workflow.add_node("reassign_developer", reassign_developer_node)
bug_workflow.add_node("close_ticket", close_ticket_node)
bug_workflow.add_node("reject_ticket", reject_ticket_node)

# 设置流程路线
bug_workflow.set_entry_point("triage")

# 添加条件边
bug_workflow.add_conditional_edges(
    "triage",
    route_decision,
    {
        "assign_developer": "assign_developer",
    }
)

bug_workflow.add_conditional_edges(
    "assign_developer",
    route_decision,
    {
        "develop_fix": "develop_fix"
    }
)

bug_workflow.add_conditional_edges(
    "develop_fix",
    route_decision,
    {
        "assign_tester": "assign_tester"
    }
)

bug_workflow.add_conditional_edges(
    "assign_tester",
    route_decision,
    {
        "verify_fix": "verify_fix"
    }
)

bug_workflow.add_conditional_edges(
    "verify_fix",
    route_decision,
    {
        "reassign_developer": "reassign_developer"
    }
)

bug_workflow.add_conditional_edges(
    "close_ticket",
    route_decision,
    {
        "end": END  # 必须映射到 END 才能停止 invoke
    }
)

bug_workflow.add_conditional_edges(
    "reject_ticket",
    route_decision,
    {
        "end": END
    }
)

bug_workflow.add_conditional_edges(
    "reassign_developer",
    route_decision,
    {
        "develop_fix": "develop_fix"
    }
)

# 编译工作流
bug_system = bug_workflow.compile()

# 测试函数
def test_bug_system():
    """测试智能BUG单流转系统"""
    print("🤖 智能BUG单流转系统测试开始...\n")
    
    # 创建测试BUG单
    test_bugs = [
        {
            "title": "系统登录时出现崩溃",
            "description": "在输入用户名和密码后点击登录按钮，系统立即崩溃并退出。重现步骤：1. 打开应用 2. 输入用户名test@example.com 3. 输入密码123456 4. 点击登录按钮 5. 应用崩溃",
            "reporter": "测试用户A"
        },
        {
            "title": "数据导出功能异常",
            "description": "导出Excel文件时，日期格式显示不正确。具体表现：日期显示为Unix时间戳而非标准日期格式，影响数据报表功能。",
            "reporter": "测试用户B"
        },
        {
            "title": "界面按钮颜色不一致",
            "description": "主页面的提交按钮颜色与其他页面不一致。主页按钮为蓝色，其他页面为绿色，需要统一视觉风格。",
            "reporter": "测试用户C"
        }
    ]
    
    results = []
    
    for i, bug_info in enumerate(test_bugs, 1):
        print(f"\n{'='*60}")
        print(f"处理第 {i} 个BUG单")
        print(f"{'='*60}")
        
        # 创建BUG单
        ticket = BugTicket(
            title=bug_info["title"],
            description=bug_info["description"],
            reporter=bug_info["reporter"]
        )
        
        print(f"新建BUG单: {ticket}")
        print(f"描述: {ticket.description}")
        
        # 初始化状态
        initial_state = {
            "ticket": ticket,
            "next_action": "triage"
        }
        
        # 运行工作流直到结束
        current_state = initial_state
        max_iterations = 10  # 防止无限循环
        iteration = 0
        
        while current_state["next_action"] != "end" and iteration < max_iterations:
            current_state = bug_system.invoke(current_state)
            iteration += 1
        
        # 收集结果
        results.append(ticket)
        
        print(f"\n📋 BUG单 {ticket.id} 最终状态: {ticket.status}")
        print(f"分类: {ticket.category}, 优先级: {ticket.priority}, 风险: {ticket.risk_level}")
        print(f"处理记录:")
        for comment in ticket.comments:
            print(f"  {comment}")
    
    # 输出统计信息
    print(f"\n{'='*60}")
    print("📊 智能测试结果统计")
    print(f"{'='*60}")
    
    status_count = {}
    for ticket in results:
        status_count[ticket.status] = status_count.get(ticket.status, 0) + 1
    
    for status, count in status_count.items():
        print(f"{status}: {count}个")
    
    total_time = sum((ticket.updated_time - ticket.created_time).total_seconds() for ticket in results)
    avg_time = total_time / len(results) if results else 0
    print(f"平均处理时间: {avg_time/60:.1f}分钟")

# 运行测试
if __name__ == "__main__":
    test_bug_system()
