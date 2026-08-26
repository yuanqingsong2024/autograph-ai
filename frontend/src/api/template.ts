/**
 * Template API compatibility module.
 *
 * The canonical implementation lives in modules/content.ts. Keep this module
 * as a thin alias so existing imports do not create a second, divergent API.
 */
import { templates } from "./modules/content";

export const templateApi = {
  getCategories: templates.getCategories,
  getTemplates: templates.getList,
  getTemplateDetail: templates.getDetail,
  createTemplate: templates.create,
  updateTemplate: templates.update,
  deleteTemplate: templates.delete,
};
