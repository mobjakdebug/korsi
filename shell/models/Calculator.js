.pragma library

// Small arithmetic grammar for the launcher. User input is never run as code.
function calculate(query) {
    const text = query.trim().replace(/^=/, "").replace(/×/g, "*").replace(/÷/g, "/").replace(/−/g, "-")
    if (!text || text.length > 128 || /[^0-9.\s+*/()%-]/.test(text)) return null
    const tokens = text.match(/\d+\.?\d*|\.\d+|\S/g) || []
    let i = 0

    function factor() {
        const t = tokens[i++]
        if (t === "-") return -factor()
        if (t === "+") return factor()
        if (t === "(") {
            const value = sum()
            return tokens[i++] === ")" ? value : NaN
        }
        return Number(t)
    }
    function product() {
        let value = factor()
        while (["*", "/", "%"].includes(tokens[i])) {
            const op = tokens[i++]
            const right = factor()
            value = op === "*" ? value * right : op === "/" ? value / right : value % right
        }
        return value
    }
    function sum() {
        let value = product()
        while (tokens[i] === "+" || tokens[i] === "-") {
            const op = tokens[i++]
            const right = product()
            value += op === "-" ? -right : right
        }
        return value
    }
    const result = sum()
    if (i !== tokens.length || !Number.isFinite(result)) return null
    return String(Number(result.toPrecision(13)))
}
