-- Each entry connects a section heading to the concepts discussed there.
-- The same data supplies PDF index marks and HTML links.
local sections = {
  {"Labor demand examples", "introduction", {"Labor demand", "Profit maximization"}},
  {"Static labor supply examples", "introduction", {"Labor supply", "Consumption and leisure"}},
  {"Aggregating over supply and demand", "introduction", {"Aggregation", "Market clearing"}},
  {"Tax and labor supply and demand", "introduction", {"Labor supply", "Taxation"}},
  {"From local to global, generalizing from derivatives to production functions", "producer_curvature", {"Production functions", "Marginal product"}},
  {"Measuring marginal rate of substitution and obtaining production function parameters", "producer_curvature", {"Marginal rate of technical substitution"}},
  {"Properties of production function and isoquant", "producer_curvature", {"Isoquants", "Production functions"}},
  {"Quasiconcavity, concavity, and homogeneity", "producer_curvature", {"Concavity", "Homogeneity", "Quasiconcavity"}},
  {"Constant input and output elasticity", "producer_curvature", {"Elasticity", "Marginal product"}},
  {"Constant Elasticity of Substitution production function", "producer_ces", {"Constant elasticity of substitution", "Elasticity of substitution"}},
  {"The CES production function family", "producer_ces", {"Cobb-Douglas production", "Leontief production", "Constant elasticity of substitution"}},
  {"Nested Constant Elasticity of Substitution production function", "producer_ces", {"Nested CES"}},
  {"Cost minimization and profit maximization", "producer_optimize", {"Cost minimization", "Profit maximization"}},
  {"Concavity of cost and convexity of profit functions", "producer_optimize", {"Concavity", "Cost function", "Profit function"}},
  {"Envelope Theorem, Implications of Optimality, Lagrange Multiplier, and Shephard's Lemma", "producer_optimize", {"Envelope theorem", "Lagrange multiplier", "Shephard's lemma"}},
  {"Dynamic human capital production function examples", "producer_exa_humancapital", {"Human capital", "Production functions"}},
  {"Entrepreneurial occupational choice", "producer_exa_discret", {"Entrepreneurship", "Occupational choice"}},
  {"Gender, production, sexual harassment, and legislation on firm size and harassment board", "producer_exa_discret", {"Firm size", "Gender", "Sexual harassment"}},
  {"Endogenous capital constraint with limited commitment", "producer_exa_credit", {"Borrowing constraints", "Limited commitment"}},
  {"Uncertainty in production, hidden information, and costly state verification", "producer_exa_credit", {"Costly state verification", "Debt contracts", "Hidden information"}},
  {"The Distribution of Productivity and Risk Across Entrepreneurs and Adverse Selection in Credit Markets", "producer_exa_credit", {"Adverse selection", "Credit markets", "Entrepreneurship"}},
  {"Binary preference over consumption bundles", "preference", {"Preferences", "Indifference curves"}},
  {"Binary preference to real-valued utility function", "preference", {"Preferences", "Utility representation"}},
  {"Willingness to Pay, Constant Elasticity, and Utility Function", "consumer_utility", {"Willingness to pay", "Marginal rate of substitution"}},
  {"CES utility with and without fixed costs", "consumer_utility", {"Constant elasticity of substitution", "Fixed costs", "Utility maximization"}},
  {"Quasilinear utility: KKT, utility maximization, and expenditure minimization", "consumer_utility", {"Expenditure minimization", "Karush-Kuhn-Tucker conditions", "Quasilinear utility"}},
  {"Utility maximization and expenditure minimization", "consumer_demand", {"Expenditure minimization", "Hicksian demand", "Marshallian demand", "Utility maximization"}},
  {"The envelope theorem applied to consumer choice", "consumer_demand", {"Envelope theorem"}},
  {"Income and substitution effects", "consumer_demand", {"Income effect", "Substitution effect"}},
  {"The Slutsky equation", "consumer_demand", {"Slutsky equation"}},
  {"Risk aversion, risk premium, constant absolute and relative risk aversion", "uncertainty_risk", {"Risk aversion", "Risk premium", "Certainty equivalent"}},
  {"Risky investment and constant absolute risk aversion", "uncertainty_risk", {"Constant absolute risk aversion", "Risky investment"}},
  {"Risky investment and constant relative risk aversion", "uncertainty_risk", {"Constant relative risk aversion", "Risky investment"}},
  {"Differences in marginal rate of substitution and mutually beneficial trades", "equilibrium_welfare", {"Bartering", "Marginal rate of substitution", "Pareto improvement"}},
  {"Formal definitions: contract curve, bartering equilibrium, and lens", "equilibrium_welfare", {"Bartering equilibrium", "Contract curve", "Lens"}},
  {"Edgeworth box with two goods and two individuals", "equilibrium_welfare", {"Edgeworth box"}},
  {"Edgeworth cube with three goods and two individuals", "equilibrium_welfare", {"Edgeworth cube"}},
  {"Walrasian equilibrium with endowments only", "equilibrium_walrasian", {"Endowment economy", "Walrasian equilibrium"}},
  {"Walras' Law and market clearing", "equilibrium_walrasian", {"Market clearing", "Walras' law"}},
  {"Walrasian equilibrium with production", "equilibrium_walrasian", {"Production", "Walrasian equilibrium"}},
  {"The First Welfare Theorem", "equilibrium_walrasian", {"First welfare theorem", "Pareto efficiency"}},
  {"The Market for childcare", "equilibrium_exa", {"Childcare markets", "Market equilibrium"}},
  {"Policy analysis and comparison", "equilibrium_exa", {"Childcare subsidies", "Policy analysis"}},
  {"Occupational choice, default, and equilibrium interest rates", "equilibrium_exa", {"Default", "Interest rates", "Occupational choice"}},
}

local by_heading, terms = {}, {}
for i, section in ipairs(sections) do
  local heading, chapter, concepts = section[1], section[2], section[3]
  local anchor = string.format("concept-index-%03d", i)
  assert(not by_heading[heading], "Duplicate indexed heading: " .. heading)
  by_heading[heading] = {anchor = anchor, concepts = concepts}
  for _, concept in ipairs(concepts) do
    terms[concept] = terms[concept] or {}
    table.insert(terms[concept], {url = chapter .. "/overview.html#" .. anchor, heading = heading})
  end
end

local function index_header(header)
  local heading = pandoc.utils.stringify(header.content):gsub("’", "'")
  local section = by_heading[heading]
  if section == nil then return nil end
  if FORMAT:match("latex") then
    local blocks = {header}
    for _, concept in ipairs(section.concepts) do
      table.insert(blocks, pandoc.RawBlock("latex", "\\index{" .. concept .. "}"))
    end
    return blocks
  elseif FORMAT:match("html") then
    return {header, pandoc.RawBlock("html", '<span id="' .. section.anchor .. '"></span>')}
  end
end

local function index_body(div)
  if div.identifier ~= "concept-index" then return nil end
  if FORMAT:match("latex") then
    return pandoc.RawBlock("latex", "\\printindex")
  elseif FORMAT:match("html") then
    local names, blocks = {}, {}
    for name in pairs(terms) do table.insert(names, name) end
    table.sort(names, function(a, b) return a:lower() < b:lower() end)
    for _, name in ipairs(names) do
      local inlines = {pandoc.Str(name), pandoc.Str(":"), pandoc.Space()}
      for i, location in ipairs(terms[name]) do
        if i > 1 then
          table.insert(inlines, pandoc.Str(";"))
          table.insert(inlines, pandoc.Space())
        end
        table.insert(inlines, pandoc.Link(location.heading, location.url))
      end
      table.insert(blocks, pandoc.Para(inlines))
    end
    return blocks
  end
end

local function index_title(header)
  if FORMAT:match("latex") and pandoc.utils.stringify(header.content) == "Index" then
    return {}
  end
end

return {
  {Header = index_header},
  {Div = index_body, Header = index_title},
}
