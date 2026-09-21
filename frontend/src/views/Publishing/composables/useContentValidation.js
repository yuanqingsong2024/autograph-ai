import { ref, computed } from "vue";
import { ElMessage } from "element-plus";

/**
 * 内容验证 composable
 * 处理发布内容的验证逻辑
 */
export function useContentValidation() {
  const validationErrors = ref([]);
  const validationWarnings = ref([]);
  const isValidating = ref(false);

  /**
   * 验证标题
   */
  const validateTitle = (title) => {
    const errors = [];
    const warnings = [];

    if (!title || title.trim().length === 0) {
      errors.push("标题不能为空");
    } else if (title.length < 2) {
      errors.push("标题至少需要2个字符");
    } else if (title.length > 100) {
      errors.push("标题不能超过100个字符");
    }

    // 检查敏感词（示例）
    const sensitiveWords = ["违禁", "敏感"];
    const hasSensitiveWord = sensitiveWords.some((word) =>
      title.includes(word),
    );
    if (hasSensitiveWord) {
      warnings.push("标题可能包含敏感词");
    }

    return { errors, warnings };
  };

  /**
   * 验证内容
   */
  const validateContent = (content) => {
    const errors = [];
    const warnings = [];

    if (!content || content.trim().length === 0) {
      errors.push("内容不能为空");
    } else if (content.length < 10) {
      warnings.push("内容过短，建议至少10个字符");
    } else if (content.length > 10000) {
      errors.push("内容不能超过10000个字符");
    }

    return { errors, warnings };
  };

  /**
   * 验证标签
   */
  const validateTags = (tags) => {
    const errors = [];
    const warnings = [];

    if (!tags || tags.length === 0) {
      warnings.push("建议添加至少一个标签");
    } else if (tags.length > 5) {
      errors.push("标签数量不能超过5个");
    }

    // 检查标签长度
    const longTags = tags.filter((tag) => tag.length > 20);
    if (longTags.length > 0) {
      warnings.push("部分标签过长，建议简化");
    }

    return { errors, warnings };
  };

  /**
   * 验证分类
   */
  const validateCategory = (category) => {
    const errors = [];
    const warnings = [];

    if (!category) {
      errors.push("请选择分类");
    }

    return { errors, warnings };
  };

  /**
   * 验证封面图
   */
  const validateCoverImage = (coverImage) => {
    const errors = [];
    const warnings = [];

    if (!coverImage) {
      warnings.push("建议添加封面图以提高吸引力");
    }

    return { errors, warnings };
  };

  /**
   * 验证平台选择
   */
  const validatePlatforms = (platforms) => {
    const errors = [];
    const warnings = [];

    if (!platforms || platforms.length === 0) {
      errors.push("请至少选择一个发布平台");
    }

    return { errors, warnings };
  };

  /**
   * 验证发布时间
   */
  const validatePublishTime = (publishTime, publishTimeType) => {
    const errors = [];
    const warnings = [];

    if (publishTimeType === "schedule") {
      if (!publishTime) {
        errors.push("请选择发布时间");
      } else {
        const now = new Date();
        const scheduleTime = new Date(publishTime);

        if (scheduleTime <= now) {
          errors.push("发布时间必须晚于当前时间");
        }

        // 检查是否太远
        const daysDiff = (scheduleTime - now) / (1000 * 60 * 60 * 24);
        if (daysDiff > 30) {
          warnings.push("发布时间距离现在超过30天");
        }
      }
    }

    return { errors, warnings };
  };

  /**
   * 验证来源链接
   */
  const validateSourceUrl = (sourceUrl, isOriginal) => {
    const errors = [];
    const warnings = [];

    if (!isOriginal && !sourceUrl) {
      errors.push("转载内容需要提供原文链接");
    } else if (sourceUrl) {
      // 简单的URL验证
      const urlPattern = /^https?:\/\/.+/;
      if (!urlPattern.test(sourceUrl)) {
        errors.push("请输入有效的URL地址");
      }
    }

    return { errors, warnings };
  };

  /**
   * 综合验证
   */
  const validateAll = (data) => {
    isValidating.value = true;
    validationErrors.value = [];
    validationWarnings.value = [];

    try {
      // 验证各个字段
      const titleResult = validateTitle(data.title);
      const contentResult = validateContent(data.content);
      const tagsResult = validateTags(data.tags);
      const categoryResult = validateCategory(data.category);
      const coverImageResult = validateCoverImage(data.coverImage);
      const platformsResult = validatePlatforms(data.platforms);
      const publishTimeResult = validatePublishTime(
        data.publishTime,
        data.publishTimeType,
      );
      const sourceUrlResult = validateSourceUrl(
        data.sourceUrl,
        data.isOriginal,
      );

      // 收集所有错误和警告
      const allResults = [
        titleResult,
        contentResult,
        tagsResult,
        categoryResult,
        coverImageResult,
        platformsResult,
        publishTimeResult,
        sourceUrlResult,
      ];

      allResults.forEach((result) => {
        validationErrors.value.push(...result.errors);
        validationWarnings.value.push(...result.warnings);
      });

      // 显示验证结果
      if (validationErrors.value.length > 0) {
        ElMessage.error(`发现 ${validationErrors.value.length} 个错误`);
        return false;
      }

      if (validationWarnings.value.length > 0) {
        ElMessage.warning(`发现 ${validationWarnings.value.length} 个警告`);
      }

      return true;
    } finally {
      isValidating.value = false;
    }
  };

  /**
   * 快速验证（只检查必填项）
   */
  const quickValidate = (data) => {
    const errors = [];

    if (!data.title || data.title.trim().length === 0) {
      errors.push("标题不能为空");
    }

    if (!data.content || data.content.trim().length === 0) {
      errors.push("内容不能为空");
    }

    if (!data.category) {
      errors.push("请选择分类");
    }

    if (!data.platforms || data.platforms.length === 0) {
      errors.push("请至少选择一个发布平台");
    }

    return errors.length === 0;
  };

  /**
   * 清空验证结果
   */
  const clearValidation = () => {
    validationErrors.value = [];
    validationWarnings.value = [];
  };

  /**
   * 是否有错误
   */
  const hasErrors = computed(() => {
    return validationErrors.value.length > 0;
  });

  /**
   * 是否有警告
   */
  const hasWarnings = computed(() => {
    return validationWarnings.value.length > 0;
  });

  /**
   * 验证通过
   */
  const isValid = computed(() => {
    return !hasErrors.value;
  });

  /**
   * 获取第一个错误
   */
  const firstError = computed(() => {
    return validationErrors.value[0] || null;
  });

  /**
   * 获取第一个警告
   */
  const firstWarning = computed(() => {
    return validationWarnings.value[0] || null;
  });

  /**
   * 内容质量评分
   */
  const getContentQualityScore = (data) => {
    let score = 0;
    const maxScore = 100;

    // 标题 (20分)
    if (data.title && data.title.length >= 10 && data.title.length <= 50) {
      score += 20;
    } else if (data.title && data.title.length > 0) {
      score += 10;
    }

    // 内容 (30分)
    if (data.content && data.content.length >= 100) {
      score += 30;
    } else if (data.content && data.content.length >= 50) {
      score += 20;
    } else if (data.content && data.content.length > 0) {
      score += 10;
    }

    // 标签 (15分)
    if (data.tags && data.tags.length >= 3) {
      score += 15;
    } else if (data.tags && data.tags.length > 0) {
      score += 10;
    }

    // 分类 (10分)
    if (data.category) {
      score += 10;
    }

    // 封面图 (15分)
    if (data.coverImage) {
      score += 15;
    }

    // 摘要 (10分)
    if (data.summary && data.summary.length >= 20) {
      score += 10;
    } else if (data.summary && data.summary.length > 0) {
      score += 5;
    }

    return Math.min(score, maxScore);
  };

  /**
   * 获取质量评级
   */
  const getQualityRating = (score) => {
    if (score >= 90)
      return { level: "excellent", text: "优秀", color: "var(--color-success)" };
    if (score >= 70) return { level: "good", text: "良好", color: "var(--color-info)" };
    if (score >= 50) return { level: "fair", text: "一般", color: "var(--color-warning)" };
    return { level: "poor", text: "较差", color: "var(--color-danger)" };
  };

  return {
    // 状态
    validationErrors,
    validationWarnings,
    isValidating,

    // 计算属性
    hasErrors,
    hasWarnings,
    isValid,
    firstError,
    firstWarning,

    // 验证方法
    validateTitle,
    validateContent,
    validateTags,
    validateCategory,
    validateCoverImage,
    validatePlatforms,
    validatePublishTime,
    validateSourceUrl,
    validateAll,
    quickValidate,
    clearValidation,

    // 质量评分
    getContentQualityScore,
    getQualityRating,
  };
}
