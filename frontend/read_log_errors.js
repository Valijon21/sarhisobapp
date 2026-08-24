import fs from 'fs';

const text = fs.readFileSync('d:/Proyekt/sarhisob_app/backend/logs/django.log', 'utf-8');
const lines = text.split('\n');

const recentLines = lines.slice(-400); // last 400 lines
const output = [];

recentLines.forEach((line, idx) => {
    if (line.includes('exception') || line.includes('error') || line.includes('fail') || line.includes('500') || line.includes('AttributeError') || line.includes('ValueError') || line.includes('KeyError') || line.includes('NameError')) {
        output.push(`--- Line ${idx} ---`);
        output.push(line);
    }
});

fs.writeFileSync('C:/Users/nout.plus/AppData/Local/Temp/log_errors.txt', output.join('\n'), 'utf-8');
console.log('Done, found', output.length, 'matching areas');
