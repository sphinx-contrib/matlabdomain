% LOCAL_FIRST A script whose local function comes first.
%
%   Code comes after the function, so MATLAB takes the file as a script.
function r = twice(x)
r = 2 * x;
end

disp(twice(3));
