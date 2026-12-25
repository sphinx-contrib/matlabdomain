function form_feed_runs()
%form_feed_runs Print the help text of lines that hold several comments.
folder = tempname;
mkdir(folder);
addpath(folder);
cleaner = onCleanup(@() remove(folder));
disp(version)
n = newline;
for code = [11 12]
    c = char(code);
    fprintf('U+%04X\n', code);
    blocks = {
        'above: two on the last line, one apart', ['% One.' n '% Two.' c '% Three.' n 'A = 1' n]
        'above: two on the last line, two apart', ['% One.' n '% Two.' c c '% Three.' n 'A = 1' n]
        'above: two on the first line, two apart', ['% One.' c c '% Two.' n '% Three.' n 'A = 1' n]
        'above: three on a line, two apart', ['% One.' c c '% Two.' c c '% Three.' n 'A = 1' n]
        'above: blanks between', ['% One.' n '% Two.' c '  ' c '  % Three.' n 'A = 1' n]
        'above: starts with the character', ['% One.' n c c '% Two.' n 'A = 1' n]
        'above: ends with the character', ['% One.' n '% Two.' c c n 'A = 1' n]
        'own: one apart', ['A = 1 % One.' c '% Two.' n]
        'own: two apart', ['A = 1 % One.' c c '% Two.' n]
        'own: two apart, a line below', ['A = 1 % One.' c c '% Two.' n '% Below.' n 'B = 1' n]
        'own: code between', ['A = [1 % One.' c '2]; % Two.' n]
        'above: starts with the character, a line below', ...
        ['% One.' n c '% Two.' n '% Three.' n 'A = 1' n]
        'above: a member on its line', ['% One.' c 'B = 1 % Two.' n 'A = 1' n]
        'above: after a block comment, two apart', ...
        ['%{' n 'Text.' n '%}' c '% One.' c c '% Two.' n 'A = 1' n]
        'own: ends with the character', ['A = 1 % One.' c c n]
        };
    for k = 1:size(blocks, 1)
        name = sprintf('zqrun_%d_%d', code, k);
        write(folder, name, ...
            ['classdef ' name n 'properties' n blocks{k, 2} 'end' n 'end' n]);
        fprintf('  %s: %s\n', blocks{k, 1}, first_help([name '.A'], c));
    end
    files = {
        'function, lead', ['% One.' c c '% Two.' n '% Three.' n 'function NAME' n 'end' n]
        'function, lead, one apart', ['% One.' c '% Two.' n '% Three.' n 'function NAME' n 'end' n]
        'function, lead, then the function on its line', ['% One.' c 'function NAME' n 'end' n]
        'function, after', ['function NAME' n '% One.' c c '% Two.' n '% Three.' n 'end' n]
        'function, after, then code on its line', ['function NAME' n '% One.' n '% Two.' c 'x = 1;' n 'end' n]
        'function, after, code between two comments', ...
        ['function NAME' n '% One.' c 'x = 1; % Two.' n '% Three.' n 'end' n]
        'classdef, after', ['classdef NAME' n '% One.' c c '% Two.' n '% Three.' n 'end' n]
        'script', ['% One.' c c '% Two.' n '% Three.' n 'x = 1;' n]
        'script, then code on its line', ['% One.' n '% Two.' c 'x = 1;' n]
        };
    for k = 1:size(files, 1)
        name = sprintf('zqfile_%d_%d', code, k);
        write(folder, name, strrep(files{k, 2}, 'NAME', name));
        fprintf('  %s: %s\n', files{k, 1}, first_help(name, c));
    end
end
end

function text = first_help(name, c)
% The help text, without the lines that help adds itself.
text = regexprep(help(name), '\n\s*Documentation for .*$', '');
if contains(text, ' is a')
    text = 'none';
end
text = strrep(strrep(strtrim(text), c, '<c>'), newline, '<LF>');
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
