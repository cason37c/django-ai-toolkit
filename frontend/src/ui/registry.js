/** 视图类型 → 组件白名单。
 *
 * 后端只会下发这里注册过的 type；未知类型退化成可折叠的 JSON，
 * 绝不渲染模型生成的 HTML。
 */
import { h } from 'vue'

import DiffCard from './DiffCard.vue'
import EntityDetailCard from './EntityDetailCard.vue'
import EntityTableCard from './EntityTableCard.vue'
import RawJsonCard from './RawJsonCard.vue'
import ResultCard from './ResultCard.vue'

const withTone = (tone) => (props) => h(ResultCard, { ...props, tone })

export const uiRegistry = {
  'entity.table': EntityTableCard,
  'entity.detail': EntityDetailCard,
  'entity.diff': DiffCard,
  'entity.created': withTone('created'),
  'entity.deleted': withTone('deleted'),
  'entity.action': withTone('action'),
}

export { RawJsonCard }
