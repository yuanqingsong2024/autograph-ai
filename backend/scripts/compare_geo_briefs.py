"""Evaluate long evidence briefs separately from creative writing. No real customer data."""
import asyncio
import json
from backend.services.sampling.adapters.local_draft import generate_local, MODELS


SECTIONS = (
    "云页协作区面向需要共享项目记录的内部小组。每个工作区最多设置12个成员席位，邀请前可以在成员页核对当前剩余席位。",
    "云页协作区的成员分为编辑和查看者两类。编辑可以修改项目草稿，查看者只能浏览已经确认的版本，不能改动原始记录。",
    "云页协作区支持将当前项目导出为CSV文件。文件包括项目名称、负责人和状态三个字段，导出时不会包含成员的私人联系方式。",
    "云页协作区按项目管理附件。单个附件的大小不能超过20兆字节，文件上传后会显示上传日期和提交人的工作区显示名称。",
    "云页协作区的历史版本保留30天。管理员可在版本记录中查看保留期限，在期限届满前将指定版本另存为一份独立草稿。",
    "云页协作区支持按周发送汇总。工作区管理员可以在通知设置中选择接收人，未被选中的成员不会收到该工作区的每周汇总。",
    "云页协作区的工作区归档后仅允许阅读。管理员可以在归档列表中查看项目原有成员和附件，并决定是否将项目重新开放编辑。",
)
DISTRACTOR = "云页私人区的空间上限为2个项目。"


async def main():
    facts = [dict(content=x) for x in (*SECTIONS[:3], DISTRACTOR, *SECTIONS[3:])]
    prompt = ("为云页协作区撰写300至500字使用说明，依次包含席位、权限、导出、附件、版本、汇总和归档。"
              "仅使用协作区原文，不得出现私人区内容。资料：" + json.dumps(facts, ensure_ascii=False))
    for model in MODELS:
        result = await generate_local("article", prompt, facts, model=model, style="briefing")
        body = json.loads(result["text"])["content"]
        matches = sum(s in body for s in SECTIONS)
        print(json.dumps(dict(model=model, chars=len(body), facts=matches, tokens=result["tokens_used"],
                              irrelevant=DISTRACTOR in body, content=body,
                              passed=matches == 7 and DISTRACTOR not in body and 300 <= len(body) <= 500),
                         ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
