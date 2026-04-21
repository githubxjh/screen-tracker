export const LOCAL_TOKEN_PATH = "data/.local_token";
export const LOCAL_UI_ENTRY_URL = "http://127.0.0.1:5000/ui/index.html";

const LOCAL_TOKEN_DIALOG_COPY = {
  reminder_settings: {
    title: "保存提醒设置",
    submitLabel: "保存并继续",
    description: `提醒设置会保存到本机。首次写入授权需要输入 ${LOCAL_TOKEN_PATH} 中的本地 Token。`,
  },
  label_correction: {
    title: "提交标签修正",
    submitLabel: "提交并继续",
    description: `标签修正会写入本地时间线历史。首次写入授权需要输入 ${LOCAL_TOKEN_PATH} 中的本地 Token。`,
  },
  intervention_response: {
    title: "响应提醒",
    submitLabel: "继续",
    description: `提醒响应会记录到本地提醒历史中。首次写入授权需要输入 ${LOCAL_TOKEN_PATH} 中的本地 Token。`,
  },
  reminder_debug: {
    title: "触发调试提醒",
    submitLabel: "触发并继续",
    description: `调试提醒会写入真实本地提醒历史，方便你立刻查看效果。首次写入授权需要输入 ${LOCAL_TOKEN_PATH} 中的本地 Token。`,
  },
  ai_perception_settings: {
    title: "保存 AI 感知设置",
    submitLabel: "保存并继续",
    description: `AI 感知设置会写入本地授权状态与 provider 配置。首次写入授权需要输入 ${LOCAL_TOKEN_PATH} 中的本地 Token。`,
  },
  ai_perception_consent: {
    title: "确认云端 AI 授权",
    submitLabel: "确认并继续",
    description: `确认云端 AI 授权会写入本地 consent 历史，并作为后续预览与真实出站的边界依据。首次写入授权需要输入 ${LOCAL_TOKEN_PATH} 中的本地 Token。`,
  },
  ai_perception_preview: {
    title: "预览 AI 感知出站",
    submitLabel: "预览并继续",
    description: `预览会记录一次本地审计结果，用于验证当前会话在现有授权下是否允许出站。首次写入授权需要输入 ${LOCAL_TOKEN_PATH} 中的本地 Token。`,
  },
  collector_control: {
    title: "变更采集状态",
    submitLabel: "确认变更",
    description: `操作采集开关或启动/关闭后台守护程序，需要输入 ${LOCAL_TOKEN_PATH} 中的本地 Token。`,
  },
  default: {
    title: "继续写入操作",
    submitLabel: "继续",
    description: `这是一次本地写入操作。首次写入授权需要输入 ${LOCAL_TOKEN_PATH} 中的本地 Token。`,
  },
};

export function buildLocalTokenDialogCopy(actionKey) {
  const base = LOCAL_TOKEN_DIALOG_COPY[actionKey] || LOCAL_TOKEN_DIALOG_COPY.default;

  return {
    ...base,
    fieldLabel: "本地 Token",
    placeholder: "粘贴 data/.local_token 中的内容",
    helpItems: [
      "这串 Token 只需在当前浏览器首次输入一次，之后会缓存到浏览器本地。",
      `建议固定通过 ${LOCAL_UI_ENTRY_URL} 打开页面，避免 localhost 和 127.0.0.1 被浏览器视为两个站点。`,
      `如果输入后仍提示无权限，请确认复制的是 ${LOCAL_TOKEN_PATH} 文件里的完整内容。`,
    ],
  };
}
