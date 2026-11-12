# CORE-EEAT 展示渲染证据（真实 Vue 渲染产物）

## badge-block

```html
<span data-v-42ce8cf5="" class="core-eeat-badge"><div data-v-42ce8cf5="" class="el-tooltip" placement="top" show-after="300"><span data-v-42ce8cf5="" class="el-tag badge-tag" data-type="{{ type }}" size="small">BLOCK · 禁止送审</span></div></span>
```

## badge-fix

```html
<span data-v-42ce8cf5="" class="core-eeat-badge"><div data-v-42ce8cf5="" class="el-tooltip" placement="top" show-after="300"><span data-v-42ce8cf5="" class="el-tag badge-tag" data-type="{{ type }}" size="small">FIX · 有修复项</span></div></span>
```

## badge-undecided-not-scored

```html
<span data-v-42ce8cf5="" class="core-eeat-badge"><div data-v-42ce8cf5="" class="el-tooltip" placement="top" show-after="300"><span data-v-42ce8cf5="" class="el-tag badge-tag" data-type="{{ type }}" size="small">未评分 / 无门禁结论</span></div></span>
```

## badge-ship

```html
<span data-v-42ce8cf5="" class="core-eeat-badge"><div data-v-42ce8cf5="" class="el-tooltip" placement="top" show-after="300"><span data-v-42ce8cf5="" class="el-tag badge-tag" data-type="{{ type }}" size="small">SHIP · 可送审（仍需人审）</span></div></span>
```

## badge-runtime-unavailable

```html
<span data-v-42ce8cf5="" class="core-eeat-badge"><div data-v-42ce8cf5="" class="el-tooltip" placement="top" show-after="300"><span data-v-42ce8cf5="" class="el-tag badge-tag" data-type="{{ type }}" size="small">审计暂不可用</span></div></span>
```

## badge-none

```html
<span data-v-42ce8cf5="" class="core-eeat-badge"><span data-v-42ce8cf5="" class="text-muted">未审计</span></span>
```

## panel-fix

```html
<div data-v-87618d01="" class="core-eeat-panel" data-testid="core-eeat-panel">
  <div data-v-87618d01="" class="panel-header"><span data-v-87618d01="" class="panel-title">CORE-EEAT 审计结论</span><span data-v-87618d01="" class="el-tag" data-type="{{ type }}" size="small">FIX</span></div><!-- 审计暂不可用（#3） -->
  <!--v-if-->
  <!-- 否决项（BLOCK） -->
  <div data-v-87618d01="" class="panel-section">
    <div data-v-87618d01="" class="section-label">否决项（禁止送审）</div>
    <ul data-v-87618d01="" class="item-list">
      <li data-v-87618d01="" class="item-row danger">CORE-EEAT-T04</li>
    </ul>
  </div><!-- 修复项清单（FIX，含一票否决封顶提示） -->
  <div data-v-87618d01="" class="panel-section">
    <div data-v-87618d01="" class="section-label"> 修复项（2） <span data-v-87618d01="" class="cap-hint">一票否决已封顶 final ≤ 59</span></div>
    <ul data-v-87618d01="" class="item-list">
      <li data-v-87618d01="" class="item-row"><span data-v-87618d01="" class="state-fail">未通过</span><span data-v-87618d01="" class="item-id mono">CORE-EEAT-T04</span><span data-v-87618d01="" class="item-reason">关联关系必要披露缺失</span>
        <!--v-if-->
      </li>
      <li data-v-87618d01="" class="item-row"><span data-v-87618d01="" class="state-partial">部分通过</span><span data-v-87618d01="" class="item-id mono">CORE-EEAT-C03</span><span data-v-87618d01="" class="item-reason">标题与正文口径不完全一致</span>
        <!--v-if-->
      </li>
    </ul>
  </div><!-- 证据缺口（UNDECIDED） -->
  <!--v-if-->
  <!-- UNDECIDED 非 gaps 时的兜底提示 -->
  <!--v-if-->
  <!-- SHIP 人工审核提示 -->
  <!--v-if-->
  <!-- 高风险领域：仅审证据与表述 -->
  <!--v-if-->
  <!-- 诚实口径 -->
  <div data-v-87618d01="" class="panel-footer"> 分数仅为质检摘要，不保证排名或 AI 引用；本审计不构成对搜索结果、引用或流量的任何承诺。 </div>
</div>
```

## panel-block

```html
<div data-v-87618d01="" class="core-eeat-panel" data-testid="core-eeat-panel">
  <div data-v-87618d01="" class="panel-header"><span data-v-87618d01="" class="panel-title">CORE-EEAT 审计结论</span><span data-v-87618d01="" class="el-tag" data-type="{{ type }}" size="small">BLOCK</span></div><!-- 审计暂不可用（#3） -->
  <!--v-if-->
  <!-- 否决项（BLOCK） -->
  <div data-v-87618d01="" class="panel-section">
    <div data-v-87618d01="" class="section-label">否决项（禁止送审）</div>
    <ul data-v-87618d01="" class="item-list">
      <li data-v-87618d01="" class="item-row danger">CORE-EEAT-C01</li>
      <li data-v-87618d01="" class="item-row danger">CORE-EEAT-R10</li>
    </ul>
  </div><!-- 修复项清单（FIX，含一票否决封顶提示） -->
  <!--v-if-->
  <!-- 证据缺口（UNDECIDED） -->
  <!--v-if-->
  <!-- UNDECIDED 非 gaps 时的兜底提示 -->
  <!--v-if-->
  <!-- SHIP 人工审核提示 -->
  <!--v-if-->
  <!-- 高风险领域：仅审证据与表述 -->
  <!--v-if-->
  <!-- 诚实口径 -->
  <div data-v-87618d01="" class="panel-footer"> 分数仅为质检摘要，不保证排名或 AI 引用；本审计不构成对搜索结果、引用或流量的任何承诺。 </div>
</div>
```

## panel-undecided-gaps

```html
<div data-v-87618d01="" class="core-eeat-panel" data-testid="core-eeat-panel">
  <div data-v-87618d01="" class="panel-header"><span data-v-87618d01="" class="panel-title">CORE-EEAT 审计结论</span><span data-v-87618d01="" class="el-tag" data-type="{{ type }}" size="small">未出分</span></div><!-- 审计暂不可用（#3） -->
  <!-- 未评分/无门禁结论 -->
  <div data-v-87618d01="" class="el-alert panel-alert" closable="false"><b>未评分 / 无门禁结论</b>
    <p>存在证据缺口（见下），未产生任何评分结论</p>
  </div><!-- 否决项（BLOCK） -->
  <!--v-if-->
  <!-- 修复项清单（FIX，含一票否决封顶提示） -->
  <!--v-if-->
  <!-- 证据缺口（UNDECIDED） -->
  <div data-v-87618d01="" class="panel-section">
    <div data-v-87618d01="" class="section-label">证据缺口（需补齐证据或人工检视）</div>
    <ul data-v-87618d01="" class="item-list">
      <li data-v-87618d01="" class="item-row"><span data-v-87618d01="" class="item-id mono">CORE-EEAT-C02</span><span data-v-87618d01="" class="item-reason">未观察到可核验证据</span></li>
    </ul>
  </div><!-- UNDECIDED 非 gaps 时的兜底提示 -->
  <div data-v-87618d01="" class="panel-section">
    <div data-v-87618d01="" class="el-alert panel-alert" closable="false"><b>证据不充分，无法出分</b>
      <p>请补齐可核验证据后重新执行 CORE-EEAT 审计；本结论不视为 SHIP，也不能作为放行依据。</p>
    </div>
  </div><!-- SHIP 人工审核提示 -->
  <!--v-if-->
  <!-- 高风险领域：仅审证据与表述 -->
  <!--v-if-->
  <!-- 诚实口径 -->
  <div data-v-87618d01="" class="panel-footer"> 分数仅为质检摘要，不保证排名或 AI 引用；本审计不构成对搜索结果、引用或流量的任何承诺。 </div>
</div>
```

## panel-ship-highrisk-medical

```html
<div data-v-87618d01="" class="core-eeat-panel" data-testid="core-eeat-panel">
  <div data-v-87618d01="" class="panel-header"><span data-v-87618d01="" class="panel-title">CORE-EEAT 审计结论</span><span data-v-87618d01="" class="el-tag" data-type="{{ type }}" size="small">SHIP</span></div><!-- 审计暂不可用（#3） -->
  <!--v-if-->
  <!-- 否决项（BLOCK） -->
  <!--v-if-->
  <!-- 修复项清单（FIX，含一票否决封顶提示） -->
  <!--v-if-->
  <!-- 证据缺口（UNDECIDED） -->
  <!--v-if-->
  <!-- UNDECIDED 非 gaps 时的兜底提示 -->
  <!--v-if-->
  <!-- SHIP 人工审核提示 -->
  <div data-v-87618d01="" class="panel-section">
    <div data-v-87618d01="" class="el-alert panel-alert" closable="false"><b>SHIP · 可送审</b>
      <p>仍须人工审核确认后方可批准发布；本审计结论不会自动批准或自动发布。</p>
    </div>
  </div><!-- 高风险领域：仅审证据与表述 -->
  <div data-v-87618d01="" class="panel-section">
    <div data-v-87618d01="" class="el-alert panel-alert" closable="false"><b>高风险领域内容</b>
      <p>本审计仅核对证据与表述，不构成医学/法律/财务等专业意见；本结论不代表任何专业审阅背书。</p>
    </div>
  </div><!-- 诚实口径 -->
  <div data-v-87618d01="" class="panel-footer"> 分数仅为质检摘要，不保证排名或 AI 引用；本审计不构成对搜索结果、引用或流量的任何承诺。 </div>
</div>
```
