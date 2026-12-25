function once_misread_code()
%once_misread_code Print how MATLAB reads code that tree-sitter-matlab misread.
tab = sprintf('\t');
z = char(26);
cases = {
    'tab_after_command', ["if false", "  edit" + tab + "f.m", "end", "format" + tab + "long", "x = 2;"]
    'end_transposed', ["y = 1:2;", "x = y(end');"]
    'end_transposed_last', ["y = 1:2;", "x = y(1, end');"]
    'end_transposed_range', ["y = 1:2;", "x = y(1:end');"]
    'after_function_end', ["function f", "end x = 2;"]
    'after_if_end', ["if false", "end x = 2;"]
    'ctrl_z', ["x = 2;", z]
    'ctrl_z_then_text', ["x = 2;", z + "x = (", "x = 3;"]
    'ctrl_z_after_code', ["x = 2; " + z + " x = (", "x = 3;"]
    'ctrl_z_first', [z, "x = 2;"]
    'ctrl_z_in_a_comment', ["% a " + z + " b", "x = 2;"]
    'ctrl_z_in_a_block', ["%{", z, "%}", "x = 2;"]
    'ctrl_z_in_a_text', ["y = 'a" + z + "b';", "x = numel(y);"]
    'ctrl_z_in_a_command', ["x = 2;", "disp a" + z + "b", "x = 3;"]
    'closer_after_percent', ["%{", "% %}", "x = (;", "%}", "x = 2;"]
    'closer_after_percents', ["%{", "%%}", "x = (;", "%}", "x = 2;"]
    'opener_after_percent', ["%{", "% %{", "%}", "x = 2;"]
    'opener_after_percents', ["%{", "%%{", "%}", "x = 2;"]
    };
folder = tempname;
mkdir(folder);
addpath(folder);
cleaner = onCleanup(@() remove(folder));
disp(version)
for k = 1:size(cases, 1)
    name = cases{k, 1};
    write(fullfile(folder, name + ".m"), cases{k, 2});
    try
        fprintf('%s: x = %s\n', name, mat2str(run_one(name)));
    catch err
        fprintf('%s: %s\n', name, err.identifier);
    end
end
write(fullfile(folder, "zqbelow.m"), ["function zqbelow", z, "% ZQBELOW Below the Ctrl-Z."]);
write(fullfile(folder, "zqbeside.m"), ["function zqbeside " + z, "% ZQBESIDE Below the Ctrl-Z."]);
for name = ["zqbelow", "zqbeside"]
    fprintf('help %s: %s\n', name, strtrim(help(name)));
end
end

function write(file, lines)
id = fopen(file, 'w');
fwrite(id, char(join(lines, newline)));
fclose(id);
rehash
end

function x = run_one(name)
x = [];
evalc(name);
end

function remove(folder)
rmpath(folder);
rmdir(folder, 's');
end
