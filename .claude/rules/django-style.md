---
description: Django/Python 编码规范
globs: songs/**/*.py,eason_project/**/*.py
alwaysApply: false
---

# Django / Python 编码规范

## 模型
- 所有模型定义在 songs/models.py
- ForeignKey 必须指定 on_delete 和 related_name
- 使用 settings.AUTH_USER_MODEL 而非 User
- class Meta 放在字段之后、__str__ 之前

## 视图
- 全部返回 JsonResponse，不使用 DRF
- 视图按功能域拆分到独立文件
- 使用 select_related() 和 prefetch_related()

## 路由
- 所有路由在 songs/urls.py 注册
- 页面路由: path('xxx/', TemplateView, name='xxx_page')
- API 路由: path('api/xxx/', view_func, name='xxx')

## 管理命令
- 使用 update_or_create 确保幂等
- API 调用间隔 >= 0.3 秒

## 已有模式
- 序列化用独立 _to_dict 函数
- 错误处理: try/except DoesNotExist 返回 error dict

## 禁止
- 不用裸 except
- 不引入新第三方依赖（除非讨论确认）
