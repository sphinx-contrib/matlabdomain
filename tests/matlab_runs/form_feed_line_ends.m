function form_feed_line_ends()
%form_feed_line_ends Print where a form feed and a vertical tab end a line.
folder = tempname;
mkdir(folder);
addpath(folder);
cleaner = onCleanup(@() remove(folder));
disp(version)
n = newline;
for code = [11 12]
    c = char(code);
    fprintf('U+%04X\n', code);
    scripts = {
        'code after a closer', ['x = 1;' n '%{' n ')' n '%}' c 'x = 2;' n]
        'every line end of a block', ['x = 1;' c '%{' c ')' c '%}' c 'x = 2;' n]
        'nested blocks', ['%{' c '%{' n ')' c '%}' n ')' n '%}' c 'x = 2;' n]
        'code after a comment', ['x = 1; % Text.' c 'x = 2;' n]
        'inside a matrix', ['x = [1' c '2]; x = numel(x);' n]
        'after three dots', ['x = 1 + ...' c '1;' n]
        'inside a text', ['x = ''a' c 'b'';' n]
        };
    for k = 1:size(scripts, 1)
        name = sprintf('zqfeed_%d_%d', code, k);
        write(folder, name, scripts{k, 2});
        fprintf('  %s: %s\n', scripts{k, 1}, run_one(name));
    end
    name = sprintf('zqfeed_%d_function', code);
    write(folder, name, ['% First.' c 'function x = ' name n 'x = 2;' n 'end' n]);
    fprintf('  a function after a comment: nargout = %d\n', nargout(name));
    name = sprintf('zqfeed_%d_line', code);
    write(folder, name, ['x = 1;' c 'x = 2;' n 'error(''a:b'', ''c'')' n]);
    try
        feval(name);
    catch exception
        fprintf('  an error on the line after one LF: line %d\n', ...
            exception.stack(1).line);
    end
    name = sprintf('zqfeed_%d_help', code);
    write(folder, name, ['function ' name n '% One.' c n '% Two.' c '% Three.' n ...
        '% Four.' n 'end' n]);
    text = strrep(strrep(help(name), c, '<c>'), n, '<LF>');
    fprintf('  help: %s\n', text);
end
end

function text = run_one(name)
x = [];
try
    evalc(name);
    text = sprintf('x = %d', x);
catch exception
    text = strtrim(regexprep(exception.message, '^.*\n', ''));
end
end

function write(folder, name, text)
file = fopen(fullfile(folder, [name '.m']), 'w');
fwrite(file, unicode2native(text, 'UTF-8'));
fclose(file);
rehash
end

function remove(folder)
rmpath(folder);
rmdir(folder, 's');
end
