function form_feed_help()
%form_feed_help Print the help text beside a form feed and a vertical tab.
folder = tempname;
mkdir(folder);
addpath(folder);
cleaner = onCleanup(@() remove(folder));
disp(version)
n = newline;
for code = [11 12]
    c = char(code);
    fprintf('U+%04X\n', code);
    files = {
        'function, note, help', ['function NAME' c '% Note.' n '% Public.' n 'end' n]
        'function, note', ['function NAME' c '% Note.' n 'end' n]
        'function, two notes, help', ...
        ['function NAME' c '% Note.' c '% Two.' n '% Public.' n 'end' n]
        'function, block comment, help', ...
        ['function NAME' c '%{' n 'Text.' n '%}' n '% Public.' n 'end' n]
        'classdef, note, help', ['classdef NAME' c '% Note.' n '% Public.' n 'end' n]
        };
    for k = 1:size(files, 1)
        name = sprintf('zqhelp_%d_%d', code, k);
        write(folder, name, strrep(files{k, 2}, 'NAME', name));
        fprintf('  %s: %s\n', files{k, 1}, first_help(name, c));
    end
    blocks = {
        'comment after B, then A', ['properties' n 'B = 1;' c '% Text.' n 'A' n]
        'two comments after B, then A', ...
        ['properties' n 'B = 1 % Text.' c c '% More.' n 'A' n]
        'comment after the keyword, then A, B', ...
        ['properties' c '% Text.' n 'A' n 'B' n]
        'comment after a closer, then A, B', ...
        ['properties' n '%{' n 'Text.' n '%}' c '% More.' n 'A' n 'B' n]
        };
    for k = 1:size(blocks, 1)
        name = sprintf('zqhelp_%d_member_%d', code, k);
        write(folder, name, ['classdef ' name n blocks{k, 2} 'end' n 'end' n]);
        fprintf('  %s: A: %s; B: %s\n', blocks{k, 1}, ...
            first_help([name '.A'], c), first_help([name '.B'], c));
    end
end
end

function text = first_help(name, c)
% The help text, without the lines that help adds itself.
text = regexprep(help(name), '\n\s*Documentation for .*$', '');
if contains(text, ' is a ')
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
