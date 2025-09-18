const fs = require('fs');
const acorn = require('acorn');
const walk = require('acorn-walk');

function analyzeJS(filePath) {
    const code = fs.readFileSync(filePath, 'utf-8');
    const ast = acorn.parse(code, { ecmaVersion: 'latest', sourceType: 'module' });

    const functions = [];
    const classes = [];

    walk.simple(ast, {
        FunctionDeclaration(node) {
            functions.push(node.id.name);
        },
        VariableDeclaration(node) {
            node.declarations.forEach(decl => {
                if (decl.init && decl.init.type === 'FunctionExpression') {
                    functions.push(decl.id.name);
                }
            });
        },
        ClassDeclaration(node) {
            classes.push(node.id.name);
        }
    });

    return {
        functions,
        classes,
        summary: generateSummary(functions, classes)
    };
}

function generateSummary(functions, classes) {
    return `
This JavaScript file defines:
- ${functions.length} functions: ${functions.join(', ')}
- ${classes.length} classes: ${classes.join(', ')}

Likely purpose:
- If classes include config, command, or screen-related names, it's likely a controller/config file.
- If there are lots of DOM methods, it's likely a UI handler.
- If many imports, it might be a main app module or entry point.
`.trim();
}

// Example usage
const result = analyzeJS('transactExplorerMain.js');
console.log(result.summary);
